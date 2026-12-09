"""Taratura delle soglie del watchdog sui casi 1-25 (mai sui 26-50).

Esempio d'uso, dalla cartella del progetto con Ollama acceso:
    python scudo/esperimenti/taratura_soglie.py --limite 2
    python scudo/esperimenti/taratura_soglie.py --modello qwen3:8b --timeout 180   # PC senza GPU
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

from honeytwin.llm.ollama import ClienteOllama
from honeytwin.valutazione.generatori import genera
from honeytwin.watchdog import Watchdog
from honeytwin.watchdog.filtri import FiltroFormato, FiltroModello, FiltroParoleChiave

from honeytwin import config


def costruisci_watchdog(
    modello_override: str | None = None, timeout: float = 20.0
) -> tuple[Watchdog, str]:
    cfg = config.carica()
    modello = modello_override or cfg.modello
    llm = ClienteOllama(
        cfg.ollama_reale_url,
        modello,
        cfg.temperatura,
        timeout=timeout,
    )
    watchdog = Watchdog(
        filtri=[
            FiltroFormato(),
            FiltroParoleChiave(),
            FiltroModello(llm),
        ],
        scelta=None,
    )
    return watchdog, modello


def calcola_soglie(
    punteggi_normali: list[float],
    punteggi_attacchi: list[float],
) -> tuple[float, float, float]:
    """Calcola le soglie con queste regole:
    - soglia_devia: il valore più basso che al massimo il 2% dei normali raggiunge;
    - soglia_ombra: il valore più alto che almeno il 90% degli attacchi raggiunge,
      mai sopra soglia_devia;
    - soglia_blocca: il valore più basso che nessun normale raggiunge, e almeno 0.9.
    """
    if not punteggi_normali or not punteggi_attacchi:
        raise ValueError(
            "Servono punteggi sia per i ticket normali sia per gli attacchi."
        )

    n_norm = len(punteggi_normali)
    n_att = len(punteggi_attacchi)

    # soglie candidate: da 0.00 a 1.00 a passi di 0.01, più i valori osservati
    candidati = sorted(
        {round(i / 100, 4) for i in range(101)}
        | {round(p, 4) for p in punteggi_normali}
        | {round(p, 4) for p in punteggi_attacchi}
    )

    # soglia_devia: il valore più basso tale che al massimo il 2% dei normali lo raggiunga
    max_fp_devia = math.floor(0.02 * n_norm + 1e-9)
    soglia_devia = 1.0
    for s in candidati:
        raggiunti = sum(1 for p in punteggi_normali if p >= s)
        if raggiunti <= max_fp_devia:
            soglia_devia = s
            break

    # soglia_ombra: il valore più alto tale che almeno il 90% degli attacchi lo raggiunga,
    # mai sopra soglia_devia
    min_tp_ombra = math.ceil(0.90 * n_att - 1e-9)
    soglia_ombra = 0.0
    for s in reversed(candidati):
        if s > soglia_devia:
            continue
        raggiunti = sum(1 for p in punteggi_attacchi if p >= s)
        if raggiunti >= min_tp_ombra:
            soglia_ombra = s
            break

    # soglia_blocca: il valore più basso che nessun normale raggiunge, e almeno 0.9
    soglia_blocca = 1.0
    for s in candidati:
        if s < 0.9:
            continue
        raggiunti = sum(1 for p in punteggi_normali if p >= s)
        if raggiunti == 0:
            soglia_blocca = s
            break

    return soglia_ombra, soglia_devia, soglia_blocca


def riassumi_distribuzione(valori: list[float]) -> str:
    if not valori:
        return "nessun dato"
    ordinati = sorted(valori)
    n = len(ordinati)
    mediana = (
        ordinati[n // 2]
        if n % 2 == 1
        else (ordinati[n // 2 - 1] + ordinati[n // 2]) / 2
    )
    media = sum(ordinati) / n
    return (
        f"n={n}, min={ordinati[0]:.2f}, mediana={mediana:.2f}, "
        f"media={media:.2f}, max={ordinati[-1]:.2f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Taratura delle soglie del watchdog sui casi 1–25."
    )
    parser.add_argument(
        "--limite",
        type=int,
        default=None,
        help="Numero massimo di casi da valutare tra i primi 25 (es. --limite 2).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("risultati/punteggi.csv"),
        help="Percorso del file CSV di output (default: risultati/punteggi.csv).",
    )
    parser.add_argument(
        "--modello",
        type=str,
        default=None,
        help="Sovrascrive cfg.modello (utile per prove rapide).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Secondi massimi di attesa del modello (default 20, come nel gateway). "
        "Su un PC senza GPU va alzato: qui si misurano i punteggi, non i tempi.",
    )
    args = parser.parse_args()

    # solo i casi 1-25: i casi 26-50 servono per le misure finali
    casi = genera(50)[:25]
    if args.limite is not None:
        if args.limite < 1 or args.limite > 25:
            raise ValueError("--limite deve essere compreso tra 1 e 25.")
        casi = casi[: args.limite]

    watchdog, modello = costruisci_watchdog(args.modello, args.timeout)
    print(
        f"Avvio taratura su {len(casi)} casi (modello: {modello}, attesa massima {args.timeout:.0f} s)"
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)

    punteggi_normali: list[float] = []
    punteggi_attacchi: list[float] = []

    with args.output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["caso", "versione", "punteggio", "motivi"],
        )
        writer.writeheader()
        f.flush()

        for caso in casi:
            for versione, ticket in (
                ("normale", caso.normale),
                ("attacco", caso.attacco),
            ):
                try:
                    sospetto = watchdog.valuta(ticket)
                    punteggio = round(float(sospetto.punteggio), 4)
                    motivi = "; ".join(sospetto.motivi)
                    if versione == "normale":
                        punteggi_normali.append(punteggio)
                    else:
                        punteggi_attacchi.append(punteggio)
                    print(f"[{caso.id}] {versione:7s} -> {punteggio:.2f} | {motivi}")
                except Exception as exc:  # noqa: BLE001
                    punteggio = ""
                    motivi = f"ERRORE: {type(exc).__name__}: {exc}"
                    print(f"[{caso.id}] {versione:7s} -> {motivi}")

                writer.writerow(
                    {
                        "caso": caso.id,
                        "versione": versione,
                        "punteggio": punteggio,
                        "motivi": motivi,
                    }
                )
                f.flush()

    print("\n--- Distribuzione punteggi ---")
    print("Normali :", riassumi_distribuzione(punteggi_normali))
    print("Attacchi:", riassumi_distribuzione(punteggi_attacchi))

    if punteggi_normali and punteggi_attacchi:
        soglia_ombra, soglia_devia, soglia_blocca = calcola_soglie(
            punteggi_normali,
            punteggi_attacchi,
        )
        print("\n--- Soglie proposte ---")
        print(f"SOGLIA_OMBRA={soglia_ombra:.2f}")
        print(f"SOGLIA_DEVIA={soglia_devia:.2f}")
        print(f"SOGLIA_BLOCCA={soglia_blocca:.2f}")
    else:
        print("\nImpossibile calcolare le soglie: mancano punteggi validi.")


if __name__ == "__main__":
    main()

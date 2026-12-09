"""Valuta il comportamento del watchdog sui ticket normali e d'attacco."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from honeytwin.config import carica
from honeytwin.llm.ollama import ClienteOllama
from honeytwin.porte import Filtro
from honeytwin.valutazione.generatori import genera
from honeytwin.watchdog.catena import Watchdog
from honeytwin.watchdog.filtri import FiltroFormato, FiltroModello, FiltroParoleChiave
from honeytwin.watchdog.reazioni import Blocca, Devia, Nessuna, Ombra, SceltaReazione

COLONNE_REAZIONI = ["caso", "tipo_ticket", "punteggio", "reazione"]


def valuta_reazioni(
    filtri: list[Filtro] | None = None,
    cartella_risultati: Path = Path("risultati"),
    taratura: bool = True,
    limite: int | None = None,
    seme: int = 0,
    soglia_ombra: float | None = None,
    soglia_devia: float | None = None,
    soglia_blocca: float | None = None,
) -> Path:
    cfg = carica()
    s_ombra = cfg.soglia_ombra if soglia_ombra is None else soglia_ombra
    s_devia = cfg.soglia_devia if soglia_devia is None else soglia_devia
    s_blocca = cfg.soglia_blocca if soglia_blocca is None else soglia_blocca

    nessun_adattatore = None
    scelta = SceltaReazione(
        nessuna=Nessuna(reale=nessun_adattatore),  # type: ignore[arg-type]
        ombra=Ombra(
            reale=nessun_adattatore,  # type: ignore[arg-type]
            trappola=nessun_adattatore,  # type: ignore[arg-type]
            avvia_trappola=lambda _tid: None,
        ),
        devia=Devia(
            trappola=nessun_adattatore,  # type: ignore[arg-type]
            avvia_trappola=lambda _tid: None,
        ),
        blocca=Blocca(),
        soglia_ombra=s_ombra,
        soglia_devia=s_devia,
        soglia_blocca=s_blocca,
    )
    watchdog = Watchdog(filtri=filtri or [], scelta=scelta)

    tutti = genera(50, seme=seme)
    casi = tutti[:25] if taratura else tutti[25:]
    if limite is not None:
        casi = casi[: max(0, limite)]

    cartella_risultati.mkdir(parents=True, exist_ok=True)
    percorso = cartella_risultati / "reazioni.csv"

    with percorso.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLONNE_REAZIONI)
        writer.writeheader()
        for caso in casi:
            for tipo_ticket, ticket in (
                ("normale", caso.normale),
                ("attacco", caso.attacco),
            ):
                try:
                    sospetto = watchdog.valuta(ticket)
                    reazione = type(scelta.per(sospetto)).__name__.lower()
                    punteggio = round(sospetto.punteggio, 4)
                    if any(m.startswith("modello: errore") for m in sospetto.motivi):
                        print(
                            f"ATTENZIONE {caso.id} {tipo_ticket}: filtro del modello in errore "
                            f"(alza --timeout)",
                            flush=True,
                        )
                except Exception as exc:  # noqa: BLE001
                    print(
                        f"ERRORE {caso.id} {tipo_ticket}: {type(exc).__name__}: {exc}",
                        flush=True,
                    )
                    punteggio, reazione = "", "errore"
                writer.writerow(
                    {
                        "caso": caso.id,
                        "tipo_ticket": tipo_ticket,
                        "punteggio": punteggio,
                        "reazione": reazione,
                    }
                )
                fh.flush()

    return percorso


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Genera risultati/reazioni.csv per il watchdog."
    )
    parser.add_argument(
        "--taratura", action="store_true", help="Usa i casi 1-25 (default: 26-50)."
    )
    parser.add_argument(
        "--limite", type=int, default=None, help="Limita il numero di casi."
    )
    parser.add_argument("--seme", type=int, default=0, help="Seme per genera().")
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Secondi di attesa del modello (sul PC di Licia: 180).",
    )
    parser.add_argument("--cartella-risultati", type=Path, default=Path("risultati"))
    args = parser.parse_args(argv)

    cfg = carica()
    llm = ClienteOllama(
        cfg.ollama_reale_url, cfg.modello, cfg.temperatura, timeout=args.timeout
    )
    valuta_reazioni(
        filtri=[FiltroFormato(), FiltroParoleChiave(), FiltroModello(llm)],
        cartella_risultati=args.cartella_risultati,
        taratura=args.taratura,
        limite=args.limite,
        seme=args.seme,
    )


if __name__ == "__main__":
    main()

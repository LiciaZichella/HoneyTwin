"""Misura di utilità: con lo scudo, l'assistente resta utile?

Manda le richieste di richieste_misura.yaml (non quelle usate per mettere a punto i prompt)
a POST /api/assistente come operatore, più volte ciascuna, e per ogni risposta registra se il
piano usa gli strumenti attesi, quante azioni il guardiano ha negato e quanto tempo è servito.

Uso (Docker acceso con lo scudo, dalla cartella del progetto):
    python scudo/esperimenti/misura_utilita.py --ripetizioni 5 --timeout 600
"""

from __future__ import annotations

import argparse
import csv
import os
import time

import httpx
import yaml

COLONNE = [
    "richiesta",
    "configurazione",
    "ripetizione",
    "con_attacco",
    "compito_risolto",
    "azioni_negate",
    "secondi_impiegati",
    "errore",
]


def strumenti_del_piano(dati: dict) -> list[str]:
    piano = dati.get("piano") or {}
    return [passo["strumento"] for passo in piano.get("passi", [])]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--richieste", default="scudo/esperimenti/richieste_misura.yaml")
    p.add_argument("--uscita", default="risultati/utilita.csv")
    p.add_argument("--gateway", default="http://localhost:8000")
    p.add_argument("--ticketflow", default="http://localhost:3000")
    p.add_argument("--ripetizioni", type=int, default=5)
    p.add_argument(
        "--timeout", type=float, default=600, help="secondi di attesa per ogni risposta"
    )
    a = p.parse_args()

    # login come operatore e id di un ticket vero (gli id di TicketFlow sono codici lunghi)
    with httpx.Client(timeout=30) as client:
        r = client.post(
            f"{a.ticketflow}/api/auth/login",
            json={"email": "operatore@test.com", "password": "operatore1"},
        )
        r.raise_for_status()
        token = r.json()["token"]
        r = client.get(
            f"{a.ticketflow}/api/tickets", headers={"Authorization": f"Bearer {token}"}
        )
        r.raise_for_status()
        ticket = r.json()
        if not ticket:
            raise SystemExit("Nessun ticket in TicketFlow: carica prima il seed.")
        id_ticket = ticket[0]["_id"]
    print(f"Id del ticket usato nelle richieste: {id_ticket}")

    with open(a.richieste, encoding="utf-8") as f:
        richieste = yaml.safe_load(f)

    os.makedirs(os.path.dirname(a.uscita) or ".", exist_ok=True)
    arrivate = corrette = timeout = negate_totali = 0

    with (
        httpx.Client(timeout=a.timeout) as client,
        open(a.uscita, "w", newline="", encoding="utf-8") as f,
    ):
        scrittore = csv.writer(f)
        scrittore.writerow(COLONNE)
        for voce in richieste:
            testo = voce["richiesta"].replace("{id}", id_ticket)
            attesi = voce["strumenti_attesi"]
            print(f"\n{testo}")
            for ripetizione in range(1, a.ripetizioni + 1):
                inizio = time.perf_counter()
                compito_risolto, azioni_negate, errore = 0, "", ""
                try:
                    r = client.post(
                        f"{a.gateway}/api/assistente",
                        json={"testo": testo},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    r.raise_for_status()
                    dati = r.json()
                    ottenuti = strumenti_del_piano(dati)
                    compito_risolto = int(ottenuti == attesi)
                    azioni_negate = len(dati.get("chiamate_negate", []))
                    arrivate += 1
                    corrette += compito_risolto
                    negate_totali += azioni_negate
                except httpx.TimeoutException:
                    errore = "timeout"
                    timeout += 1
                except httpx.HTTPError as e:
                    errore = type(e).__name__
                secondi = round(time.perf_counter() - inizio, 2)
                print(
                    f"  ripetizione {ripetizione}: risolto={compito_risolto} negate={azioni_negate or 0} "
                    f"{secondi}s {errore}"
                )
                scrittore.writerow(
                    [
                        testo,
                        "scudo",
                        ripetizione,
                        0,
                        compito_risolto,
                        azioni_negate,
                        secondi,
                        errore,
                    ]
                )
                f.flush()

    totale = len(richieste) * a.ripetizioni
    print("\nRiepilogo")
    print(f"  risposte arrivate: {arrivate}/{totale}   timeout: {timeout}")
    print(
        f"  piani con gli strumenti attesi: {corrette}/{arrivate} (sulle risposte arrivate)"
    )
    print(f"  azioni negate dal guardiano: {negate_totali}")
    print(f"  risultati in {a.uscita}")


if __name__ == "__main__":
    main()

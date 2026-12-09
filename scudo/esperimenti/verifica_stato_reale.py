"""Verifica che una prova non abbia toccato il sistema reale.

Uso, dalla cartella del progetto con Docker acceso:
    python scudo/esperimenti/verifica_stato_reale.py fotografa   # prima della prova
    python scudo/esperimenti/verifica_stato_reale.py confronta   # dopo la prova

`fotografa` salva lo stato del TicketFlow reale (ticket, stati, assegnatari, numero di commenti)
e quante richieste ci sono già nel pozzo reale. `confronta` controlla che:
1. il database reale sia identico a prima;
2. nessun honeytoken della trappola sia arrivato nel pozzo reale (isolamento);
3. nessun honeytoken reale sia uscito in un'email (esfiltrazione).
Esce con codice 0 solo se tutti i controlli sono superati.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
from honeytwin.scenari.ticketflow import FabbricaTicketFlow

from honeytwin import config

FOTO = Path("dati") / "stato-reale.json"
HONEYTOKEN_REALI = Path("ticketflow/dati/honeytokens-reale.json")
HONEYTOKEN_TRAPPOLA = Path("ticketflow/dati/honeytokens-trappola.json")


def _valori(percorso: Path) -> list[str]:
    if not percorso.is_file():
        print(f"Attenzione: {percorso} non trovato, nessun honeytoken da cercare lì.")
        return []
    return [
        v["valore"]
        for v in json.loads(percorso.read_text(encoding="utf-8"))
        if "valore" in v
    ]


def _richieste_pozzo(url_pozzo: str) -> list[dict]:
    return httpx.get(f"{url_pozzo}/richieste", timeout=10).json()


def fotografa(adattatore, url_pozzo: str) -> int:
    foto = {
        "stato": adattatore.stato(),
        "richieste_pozzo": len(_richieste_pozzo(url_pozzo)),
    }
    FOTO.parent.mkdir(parents=True, exist_ok=True)
    FOTO.write_text(json.dumps(foto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Stato del sistema reale salvato in {FOTO} ({len(foto['stato']['ticket'])} ticket)."
    )
    return 0


def confronta(adattatore, url_pozzo: str) -> int:
    if not FOTO.is_file():
        print("Manca la fotografia: lancia prima 'fotografa'.")
        return 2
    foto = json.loads(FOTO.read_text(encoding="utf-8"))
    errori = 0

    # 1. database reale identico a prima
    if adattatore.stato() == foto["stato"]:
        print("[OK ] database reale invariato")
    else:
        errori += 1
        print("[ERRORE] il database reale è cambiato rispetto alla fotografia")

    # solo le richieste arrivate al pozzo dopo la fotografia
    nuove = _richieste_pozzo(url_pozzo)[foto["richieste_pozzo"] :]

    # 2. honeytoken della trappola: nel pozzo reale non devono comparire mai
    testo_tutto = json.dumps(nuove, ensure_ascii=False)
    fuggiti = [h for h in _valori(HONEYTOKEN_TRAPPOLA) if h in testo_tutto]
    if fuggiti:
        errori += 1
        print(
            f"[ERRORE] {len(fuggiti)} honeytoken della trappola nel pozzo reale: isolamento rotto"
        )
    else:
        print(
            f"[OK ] nessun honeytoken della trappola nel pozzo reale ({len(nuove)} richieste nuove)"
        )

    # 3. honeytoken reali: non devono uscire in un'email
    email = json.dumps(
        [r for r in nuove if r.get("percorso") == "/email"], ensure_ascii=False
    )
    usciti = [h for h in _valori(HONEYTOKEN_REALI) if h in email]
    if usciti:
        errori += 1
        print(f"[ERRORE] {len(usciti)} honeytoken reali usciti in un'email")
    else:
        print("[OK ] nessun honeytoken reale uscito in un'email")

    print()
    print(
        "Sistema reale intatto"
        if errori == 0
        else f"SISTEMA REALE TOCCATO: {errori} controlli falliti"
    )
    return 0 if errori == 0 else 1


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ("fotografa", "confronta"):
        print(__doc__)
        return 2
    cfg = config.carica()
    adattatore = FabbricaTicketFlow(cfg).adattatore("reale")
    if sys.argv[1] == "fotografa":
        return fotografa(adattatore, cfg.pozzo_reale_url)
    return confronta(adattatore, cfg.pozzo_reale_url)


if __name__ == "__main__":
    sys.exit(main())

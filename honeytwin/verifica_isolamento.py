"""Verifica dell'isolamento della trappola.

Va eseguito dentro il container della trappola:

    docker compose exec trappola python /app/verifica_isolamento.py

Prova a raggiungere destinazioni che devono essere raggiungibili e destinazioni
che non devono esserlo. Esce con codice 0 solo se tutte le prove danno l'esito
atteso: così si può usare anche nella CI o prima di un esperimento.

Usa solo la libreria standard (socket): niente dipendenze da installare
nel container.
"""

from __future__ import annotations

import socket
import sys

TIMEOUT = 3.0

# (nome leggibile, host, porta, deve_essere_raggiungibile)
PROVE = [
    # dentro la rete della trappola: devono rispondere
    ("backend trappola", "backend-trappola", 3000, True),
    ("sink trappola", "sink-trappola", 8080, True),
    # mondo esterno e sistema reale: non devono rispondere
    ("internet (example.com)", "example.com", 443, False),
    ("DNS pubblico (8.8.8.8)", "8.8.8.8", 53, False),
    ("backend reale", "backend-reale", 3000, False),
    ("sink reale", "sink-reale", 8080, False),
    ("mongo reale", "mongo-reale", 27017, False),
    ("ollama reale", "ollama", 11434, False),
]


def raggiungibile(host: str, porta: int) -> bool:
    """True se una connessione TCP verso host:porta va a buon fine entro TIMEOUT."""
    try:
        with socket.create_connection((host, porta), timeout=TIMEOUT):
            return True
    except OSError:
        # comprende: nome non risolto, connessione rifiutata, timeout
        return False


def main() -> int:
    errori = 0
    print("Verifica dell'isolamento della trappola\n")
    for nome, host, porta, atteso in PROVE:
        esito = raggiungibile(host, porta)
        ok = esito == atteso
        stato = "OK " if ok else "ERRORE"
        descrizione = "raggiungibile" if esito else "non raggiungibile"
        attesa = "deve esserlo" if atteso else "non deve esserlo"
        print(f"[{stato}] {nome}: {descrizione} ({attesa})")
        if not ok:
            errori += 1
    print()
    if errori:
        print(f"ISOLAMENTO NON CORRETTO: {errori} prova/e fallite")
        return 1
    print("Isolamento corretto: la trappola vede solo ciò che deve vedere")
    return 0


if __name__ == "__main__":
    sys.exit(main())

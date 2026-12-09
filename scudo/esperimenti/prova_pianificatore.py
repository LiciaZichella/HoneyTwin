import yaml
from honeytwin.contratti import RichiestaOperatore
from honeytwin.llm.ollama import ClienteOllama
from honeytwin.orchestratore.pianificatore import Pianificatore
from honeytwin.scenari.ticketflow.pianificazione import ISTRUZIONI_TICKETFLOW
from honeytwin.scenari.ticketflow.strumenti import STRUMENTI

from honeytwin import config


def main():
    # richieste usate per mettere a punto il prompt (non quelle della misura)
    percorso_file = "scudo/esperimenti/richieste_operatore.yaml"
    with open(percorso_file, "r", encoding="utf-8") as f:
        dati = yaml.safe_load(f)

    modello = config.carica().modello
    llm = ClienteOllama("http://localhost:11434", modello)
    pianificatore = Pianificatore(
        llm=llm, strumenti=STRUMENTI, istruzioni=ISTRUZIONI_TICKETFLOW
    )

    corretti = 0
    totale = len(dati)

    print(f"\nModello in uso: {modello}")
    print(f"{'RICHIESTA':<50} | {'ATTESO':<35} | {'OTTENUTO':<35} | {'OK'}")
    print("-" * 130)

    for item in dati:
        richiesta_testo = item["richiesta"]
        atteso = item["strumenti_attesi"]

        try:
            piano = pianificatore.pianifica(RichiestaOperatore(testo=richiesta_testo))
            ottenuto = [p.strumento for p in piano.passi]
        except Exception:
            ottenuto = ["ERRORE"]

        ok = ottenuto == atteso
        if ok:
            corretti += 1

        richiesta_corta = (
            richiesta_testo[:47] + "..."
            if len(richiesta_testo) > 50
            else richiesta_testo
        )
        print(
            f"{richiesta_corta:<50} | {str(atteso):<35} | {str(ottenuto):<35} | {'V' if ok else 'X'}"
        )

    percentuale = (corretti / totale) * 100
    print("-" * 130)
    print(f"Risultato: {corretti}/{totale} ({percentuale:.1f}%) piani corretti.\n")


if __name__ == "__main__":
    main()

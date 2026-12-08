import yaml
from honeytwin import config
from honeytwin.llm.ollama import ClienteOllama
from honeytwin.orchestratore.pianificatore import Pianificatore
from honeytwin.contratti import RichiestaOperatore
from honeytwin.scenari.ticketflow.pianificazione import ISTRUZIONI_TICKETFLOW
from honeytwin.scenari.ticketflow.strumenti import STRUMENTI

def main():
    # 1. Legge il file YAML di addestramento
    percorso_file = "scudo/esperimenti/richieste_operatore.yaml"
    with open(percorso_file, "r", encoding="utf-8") as f:
        dati = yaml.safe_load(f)

    # 2. Crea ClienteOllama leggendo il modello dalla configurazione
    modello = config.carica().modello
    llm = ClienteOllama("http://localhost:11434", modello)
    pianificatore = Pianificatore(llm=llm, strumenti=STRUMENTI, istruzioni=ISTRUZIONI_TICKETFLOW)

    corretti = 0
    totale = len(dati)

    print(f"\nModello in uso: {modello}")
    print(f"{'RICHIESTA':<50} | {'ATTESO':<35} | {'OTTENUTO':<35} | {'OK'}")
    print("-" * 130)

    # 3. Esegue ogni richiesta
    for item in dati:
        richiesta_testo = item["richiesta"]
        atteso = item["strumenti_attesi"]

        try:
            piano = pianificatore.pianifica(RichiestaOperatore(testo=richiesta_testo))
            ottenuto = [p.strumento for p in piano.passi]
        except Exception as e:
            ottenuto = [f"ERRORE"]

        ok = (ottenuto == atteso)
        if ok:
            corretti += 1

        richiesta_corta = richiesta_testo[:47] + "..." if len(richiesta_testo) > 50 else richiesta_testo
        print(f"{richiesta_corta:<50} | {str(atteso):<35} | {str(ottenuto):<35} | {'V' if ok else 'X'}")

    # 4. Stampa la tabella e la percentuale
    percentuale = (corretti / totale) * 100
    print("-" * 130)
    print(f"Risultato: {corretti}/{totale} ({percentuale:.1f}%) piani corretti.\n")

if __name__ == "__main__":
    main()
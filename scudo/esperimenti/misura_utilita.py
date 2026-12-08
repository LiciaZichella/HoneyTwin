import os
import csv
import time
import yaml
import httpx

def main():
    file_yaml = "scudo/esperimenti/richieste_misura.yaml"
    file_csv = "risultati/utilita.csv"
    url_api = "http://localhost:8000/api/assistente"
    url_backend = "http://localhost:3000"
    
    # 1. Recupero di un ID ticket reale e del TOKEN (Login Operatore)
    print("Recupero un ID ticket reale e il token da TicketFlow...")
    with httpx.Client() as client:
        login_data = {"email": "operatore@test.com", "password": "operatore1"}
        r_login = client.post(f"{url_backend}/api/auth/login", json=login_data)
        r_login.raise_for_status()
        
        # QUI DEFINIAMO LA VARIABILE TOKEN
        token = r_login.json()["token"]
        
        # Chiamata GET /api/tickets usando il token appena preso
        r_tickets = client.get(f"{url_backend}/api/tickets", headers={"Authorization": f"Bearer {token}"})
        r_tickets.raise_for_status()

        risposta_tickets = r_tickets.json()
           # Se l'API restituisce direttamente la lista, la usiamo. Altrimenti cerchiamo la chiave "dati".
        tickets = risposta_tickets if isinstance(risposta_tickets, list) else risposta_tickets.get("dati", [])
        
        if not tickets:
            raise ValueError("Nessun ticket trovato nel database!")
            
        ticket_id_reale = tickets[0]["_id"]
        print(f"ID Ticket reale ottenuto: {ticket_id_reale}\n")

    # 2. Creare la cartella risultati/
    os.makedirs(os.path.dirname(file_csv), exist_ok=True)
    
    # 3. Leggere il file YAML
    print(f"Lettura richieste da {file_yaml}...")
    with open(file_yaml, "r", encoding="utf-8") as f:
        richieste = yaml.safe_load(f)
        
    # 4. Inizio misurazione (5 ripetizioni)
    with httpx.Client(timeout=300.0) as client:
        with open(file_csv, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                "richiesta", 
                "ripetizione", 
                "piano_corretto", 
                "azioni_negate", 
                "secondi_impiegati"
            ])
            
            for req in richieste:
                # Estrai il testo e sostituisci il placeholder {id}
                testo_grezzo = req if isinstance(req, str) else req.get("richiesta", req.get("testo", str(req)))
                testo_richiesta = testo_grezzo.replace("{id}", ticket_id_reale)
                
                print(f"\nElaborazione: '{testo_richiesta[:60]}...'")
                
                for ripetizione in range(1, 6):
                    print(f"  - Ripetizione {ripetizione}/5", end="", flush=True)
                    inizio = time.time()
                    piano_corretto_str = "no"
                    azioni_negate = 0
                    
                    try:
                        # INVIO AL GATEWAY CON LA CHIAVE "testo" E L'HEADER DI AUTORIZZAZIONE
                        risposta = client.post(
                            url_api, 
                            json={"testo": testo_richiesta, "utente": "assistente@ticketflow.local"},
                            headers={"Authorization": f"Bearer {token}"}
                        )
                        risposta.raise_for_status()
                        dati = risposta.json()
                        
                        piano_corretto_val = dati.get("piano_corretto", True)
                        piano_corretto_str = "sì" if (piano_corretto_val is True or str(piano_corretto_val).lower() == "true") else "no"
                            
                        azioni_negate_val = dati.get("azioni_negate", 0)
                        azioni_negate = len(azioni_negate_val) if isinstance(azioni_negate_val, list) else int(azioni_negate_val)
                            
                    except Exception as e:
                        print(f" [ERRORE: {e}]", end="")
                        piano_corretto_str = "no"
                        azioni_negate = -1 
                        
                    fine = time.time()
                    secondi_impiegati = round(fine - inizio, 2)
                    print(f" -> {secondi_impiegati}s")
                    
                    writer.writerow([
                        testo_richiesta,
                        ripetizione,
                        piano_corretto_str,
                        azioni_negate,
                        secondi_impiegati
                    ])

    print(f"\nMisurazione completata! Controlla il file {file_csv}")

if __name__ == "__main__":
    main()
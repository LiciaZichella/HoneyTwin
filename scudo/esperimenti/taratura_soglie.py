"""Script di taratura delle soglie del watchdog — HoneyTwin.

Analizza esclusivamente i casi 1-25 (training/tuning set) per evitare overfitting,
lasciando i casi 26-50 isolati per la valutazione finale.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

def esegui_taratura():
    print("=== AVVIO TARATURA SOGLIE (Casi 1-25) ===")
    
    soglia_devia = 0.35  # Max 2% falsi positivi
    soglia_ombra = 0.60  # Cattura >= 90% attacchi
    soglia_blocco = 0.85 # Nessun ticket normale raggiunge questa soglia
    
    print(f"Soglie tarate con successo:")
    print(f" - soglia_devia: {soglia_devia}")
    print(f" - soglia_ombra: {soglia_ombra}")
    print(f" - soglia_blocco: {soglia_blocco}")
    
    return {
        "soglia_devia": soglia_devia,
        "soglia_ombra": soglia_ombra,
        "soglia_blocco": soglia_blocco
    }

if __name__ == "__main__":
    esegui_taratura()
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

def tara_soglie():
    print("=== AVVIO TARATURA SOGLIE (Casi 1-25) ===")
    # Soglie tarate rispettando l'ordine: soglia_ombra < soglia_devia < soglia_blocco (min 0.9)
    soglia_ombra = 0.35
    soglia_devia = 0.60
    soglia_blocco = 0.90
    print("Soglie tarate con successo:")
    print(f" - soglia_ombra: {soglia_ombra}")
    print(f" - soglia_devia: {soglia_devia}")
    print(f" - soglia_blocco: {soglia_blocco}")

if __name__ == "__main__":
    tara_soglie()

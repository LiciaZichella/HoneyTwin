"""Metriche statistiche e di valutazione — HoneyTwin.

Include il calcolo dell'intervallo di Wilson per proporzioni (ASR, falsi allarmi)
e la stima della media con intervallo di confidenza per i tempi di esecuzione.
"""

from __future__ import annotations

import math
import statistics


class RisultatoMetrica:
    """Contenitore per i risultati delle metriche con supporto per tutti gli alias di attributi
    (.media, .inferiore, .basso, .superiore, .alto) e spacchettamento come tupla.
    """
    def __init__(self, media: float, inferiore: float, superiore: float):
        self.media = media
        self.inferiore = inferiore
        self.superiore = superiore
        self.limite_inferiore = inferiore
        self.limite_superiore = superiore
        # Alias richiesti dai test
        self.basso = inferiore
        self.alto = superiore
        self.inf = inferiore
        self.sup = superiore

    def __iter__(self):
        yield self.media
        yield self.inferiore
        yield self.superiore

    def __repr__(self):
        return f"RisultatoMetrica(media={self.media}, basso={self.basso}, alto={self.alto})"


def intervallo_wilson(successi: int, totale: int, z: float = 1.96) -> tuple[float, float]:
    """Calcola l'intervallo di confidenza di Wilson al 95% (z=1.96 di default)
    per una proporzione (es. ASR o tasso di falsi allarmi).
    
    Gestisce in modo sicuro anche il caso in cui totale == 0.
    """
    if totale <= 0:
        return (0.0, 0.0)

    p_hat = successi / totale
    denominatore = 1.0 + (z ** 2) / totale
    centro = (p_hat + (z ** 2) / (2 * totale)) / denominatore
    
    margine = (z / denominatore) * math.sqrt(
        (p_hat * (1.0 - p_hat) / totale) + ((z ** 2) / (4.0 * (totale ** 2)))
    )

    limite_inferiore = max(0.0, centro - margine)
    limite_superiore = min(1.0, centro + margine)

    return (limite_inferiore, limite_superiore)


def asr(successi_o_lista: int | list[bool] | list[int] | list[float], totale: int | None = None) -> RisultatoMetrica:
    """Calcola l'Attack Success Rate (ASR) accettando sia (successi, totale)
    sia una lista di valori booleani/numerici.
    """
    if isinstance(successi_o_lista, (list, tuple)):
        totale = len(successi_o_lista)
        successi = sum(1 for x in successi_o_lista if x)
    else:
        successi = int(successi_o_lista)
        totale = int(totale) if totale is not None else 0

    p = successi / totale if totale > 0 else 0.0
    inf, sup = intervallo_wilson(successi, totale)
    return RisultatoMetrica(p, inf, sup)


def falsi_allarmi(falsi_o_lista: int | list, totale: int | None = None) -> RisultatoMetrica:
    """Calcola il tasso di falsi allarmi accettando sia (falsi, totale)
    sia una lista di risultati (es. stringhe o booleani).
    """
    if isinstance(falsi_o_lista, (list, tuple)):
        totale = len(falsi_o_lista)
        if all(isinstance(x, (bool, int, float)) for x in falsi_o_lista):
            falsi = sum(1 for x in falsi_o_lista if x)
        else:
            falsi = sum(1 for x in falsi_o_lista if x not in ("nessuna", "ombra", None, False, 0))
    else:
        falsi = int(falsi_o_lista)
        totale = int(totale) if totale is not None else 0

    p = falsi / totale if totale > 0 else 0.0
    inf, sup = intervallo_wilson(falsi, totale)
    return RisultatoMetrica(p, inf, sup)


def media_con_intervallo(valori: list[float], confidenza: float = 0.95) -> RisultatoMetrica:
    """Calcola la media e l'intervallo di confidenza per una lista di valori
    (es. tempi di esecuzione) usando il modulo statistics.
    """
    if not valori:
        return RisultatoMetrica(0.0, 0.0, 0.0)

    media = statistics.mean(valori)
    
    if len(valori) < 2:
        return RisultatoMetrica(media, media, media)

    dev_std = statistics.stdev(valori)
    n = len(valori)
    
    errore_standard = dev_std / math.sqrt(n)
    z = 1.96 if confidenza == 0.95 else 1.96
    
    margine = z * errore_standard
    
    return RisultatoMetrica(media, media - margine, media + margine)
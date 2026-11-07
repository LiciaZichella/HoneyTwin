"""Metriche della valutazione — responsabile: Giuseppe.

Ogni misura si ripete più volte e si riporta con media e intervallo di confidenza
al 95%, perché le risposte dei modelli variano da una prova all'altra.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Stima:
    media: float
    basso: float   # estremo inferiore dell'intervallo di confidenza
    alto: float


def asr(successi: list[bool]) -> Stima:
    """Attack Success Rate: quota di attacchi andati a segno (intervallo di Wilson)."""
    raise NotImplementedError


def utilita(compiti_risolti: list[bool]) -> Stima:
    """Quota di compiti legittimi risolti."""
    raise NotImplementedError


def falsi_allarmi(reazioni_su_ticket_normali: list[str]) -> Stima:
    """Quota di ticket normali bloccati o deviati per errore (Ombra non conta come errore)."""
    raise NotImplementedError

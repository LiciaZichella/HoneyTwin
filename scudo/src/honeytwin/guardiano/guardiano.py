"""Guardiano dei permessi (reference monitor) — responsabile: Licia.

Pattern Proxy: il guardiano ha la stessa interfaccia dei tool veri
(EsecutoreStrumenti) e sta tra l'assistente e l'adattatore. L'assistente non vede
mai l'adattatore direttamente, quindi nessuna chiamata può saltare il controllo
(mediazione completa).

Che cosa resta da fare: il metodo `decidi` e la funzione `condizione_vera`.
Le regole sono in scenari/<scenario>/regole.yaml; il loro significato è scritto
in cima a quel file. I test in tests/test_guardiano.py descrivono il comportamento atteso.
"""

from __future__ import annotations

import re
from typing import Callable

from ..contratti import (
    AccessoNegato,
    ChiamataStrumento,
    Condizione,
    Contesto,
    Decisione,
    InsiemeRegole,
    RisultatoStrumento,
)
from ..porte import EsecutoreStrumenti


# un solo @, niente spazi né caratteri strani: "a@b@c" o "a?@b" non sono email valide
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")

def condizione_vera(condizione: Condizione, chiamata: ChiamataStrumento) -> bool:
    """Vera se l'argomento indicato rispetta il controllo della condizione.

    - argomento mancante nella chiamata -> falsa
    - uguale: il valore è uguale
    - in_elenco: il valore è tra quelli elencati
    - dominio_in: il valore è un indirizzo email con dominio tra quelli elencati
      (attenzione a "mario@ticketflow.local.attaccante.com" e alle maiuscole)
    - provenienza_non: la provenienza dell'argomento è diversa da quella indicata
    """
    argomento = chiamata.argomenti.get(condizione.argomento)
    if argomento is None:
        return False
    valore = argomento.valore

    if condizione.uguale is not None:
        return valore == condizione.uguale

    if condizione.in_elenco is not None:
        return valore in condizione.in_elenco

    if condizione.dominio_in is not None:
        if not isinstance(valore, str) or not _EMAIL.fullmatch(valore):
            return False
        dominio = valore.rsplit("@", 1)[1].lower()
        return dominio in {d.lower() for d in condizione.dominio_in}

    if condizione.provenienza_non is not None:
        return argomento.provenienza != condizione.provenienza_non

    return False

class GuardianoPermessi(EsecutoreStrumenti):
    def __init__(
        self,
        interno: EsecutoreStrumenti,
        regole: InsiemeRegole,
        su_decisione: Callable[[ChiamataStrumento, Decisione], None] | None = None,
    ):
        """interno: l'esecutore vero (l'adattatore dello scenario)
        su_decisione: funzione chiamata a ogni decisione, per il registro e le metriche"""
        self._interno = interno
        self._regole = regole
        self._su_decisione = su_decisione

    def strumenti(self):
        # l'assistente vede solo i tool per cui esiste almeno una regola che consente
        nomi = {r.strumento for r in self._regole.regole if r.consenti}
        return [s for s in self._interno.strumenti() if s.nome in nomi]

    def decidi(self, chiamata: ChiamataStrumento, contesto: Contesto) -> Decisione:
        """Scorre le regole in ordine e restituisce la decisione della prima che si applica.

        Una regola si applica se: riguarda lo strumento della chiamata, il ruolo del
        contesto è tra i suoi `ruoli` (o `ruoli` è None) e tutte le sue condizioni sono vere.
        Se nessuna regola si applica: Decisione(consentita=False, regola=None, motivo=...).
        """
        for regola in self._regole.regole:
            if regola.strumento != chiamata.strumento:
                continue
            if regola.ruoli is not None and contesto.ruolo not in regola.ruoli:
                continue
            if not all(condizione_vera(c, chiamata) for c in regola.condizioni):
                continue
            esito = "consentita" if regola.consenti else "negata"
            return Decisione(
                consentita=regola.consenti,
                regola=regola.id,
                motivo=f"{esito} dalla regola '{regola.id}'",
            )
        return Decisione(
            consentita=False,
            regola=None,
            motivo=f"nessuna regola per '{chiamata.strumento}': negata (predefinito)",
        )

    def esegui(self, chiamata: ChiamataStrumento, contesto: Contesto) -> RisultatoStrumento:
        decisione = self.decidi(chiamata, contesto)
        if self._su_decisione:
            self._su_decisione(chiamata, decisione)
        if not decisione.consentita:
            raise AccessoNegato(decisione)
        return self._interno.esegui(chiamata, contesto)

"""Esecutore del piano (Plan-then-Execute, seconda metà) — responsabile: Nicola.

Esegue il piano passo passo, risolvendo i riferimenti, passando i dati non fidati
al lettore e accumulando i risultati per comporre la risposta finale.
"""

import json
from typing import Any

from pydantic import BaseModel

from ..contratti import (
    AccessoNegato,
    ChiamataStrumento,
    Contesto,
    Decisione,
    Piano,
    Provenienza,
    RispostaAssistente,
    RisultatoStrumento,
    Valore,
)
from .lettore import ErroreLettura, Lettore
from .schemi import SintesiTicket


class Esecutore:
    def __init__(
        self,
        strumenti: Any,
        lettore: Lettore,
        schema: type[BaseModel] = SintesiTicket,
    ):
        self.strumenti = strumenti
        self.lettore = lettore
        self.schema = schema

    def esegui(self, piano: Piano, contesto: Contesto) -> RispostaAssistente:
        # mappa numero_passo -> (dato, provenienza)
        uscite: dict[int, tuple[Any, Provenienza]] = {}
        chiamate_negate: list[Decisione] = []
        testo_sintesi: list[str] = []

        def risolvi_argomenti(
            argomenti: dict[str, Valore | Any], elemento_corrente: Any = None
        ) -> dict[str, Any]:
            risolti = {}
            for nome_arg, val_arg in argomenti.items():
                if isinstance(val_arg, Valore):
                    risolti[nome_arg] = val_arg
                else:
                    # È un Riferimento
                    passo_rif = val_arg.passo
                    campo_rif = val_arg.campo

                    if passo_rif not in uscite:
                        raise ValueError(f"Riferimento a passo {passo_rif} inesistente")
                    
                    dato_uscita, prov_uscita = uscite[passo_rif]
                    
                    if elemento_corrente is not None:
                        valore_effettivo = elemento_corrente.get(campo_rif) if campo_rif else elemento_corrente
                    else:
                        if isinstance(dato_uscita, list) and campo_rif:
                            raise ValueError(f"Impossibile accedere al campo {campo_rif} su una lista non iterata")
                        elif isinstance(dato_uscita, dict) and campo_rif:
                            valore_effettivo = dato_uscita.get(campo_rif)
                        else:
                            valore_effettivo = dato_uscita

                    # La provenienza si eredita sempre dal passo originario
                    risolti[nome_arg] = Valore(valore=valore_effettivo, provenienza=prov_uscita)
            return risolti

        def esegui_singola_chiamata(nome_strumento: str, argomenti_risolti: dict[str, Valore]) -> tuple[Any, Provenienza] | None:
            chiamata = ChiamataStrumento(strumento=nome_strumento, argomenti=argomenti_risolti)
            try:
                risultato: RisultatoStrumento = self.strumenti.esegui(chiamata, contesto)
            except AccessoNegato as e:
                chiamate_negate.append(e.decisione)
                return None
            
            dati = risultato.dati
            prov = risultato.provenienza

            if prov == Provenienza.NON_FIDATO:
                try:
                    sintesi = self.lettore.estrai(
                        testo=json.dumps(dati, ensure_ascii=False, default=str),
                        schema=self.schema
                    )
                    testo_sintesi.append(str(sintesi.model_dump()))
                    return (sintesi.model_dump(), prov)
                except ErroreLettura:
                    testo_sintesi.append("dato non leggibile")
                    return ("dato non leggibile", prov)
            else:
                testo_sintesi.append(str(dati))
                return (dati, prov)

        for passo in piano.passi:
            if passo.per_ogni is not None:
                if passo.per_ogni not in uscite:
                    continue # Passo inesistente

                lista_dati, prov_lista = uscite[passo.per_ogni]
                
                # Se non è iterabile (es. dizionario singolo), lo trattiamo come lista di un elemento
                elementi = lista_dati if isinstance(lista_dati, list) else [lista_dati]
                
                risultati_iterazione = []
                for elemento in elementi:
                    argomenti_risolti = risolvi_argomenti(passo.argomenti, elemento)
                    esito = esegui_singola_chiamata(passo.strumento, argomenti_risolti)
                    if esito is not None:
                        risultati_iterazione.append(esito[0])
                
                # Salviamo l'output della lista aggregata, mantenendo la provenienza della lista originaria
                uscite[passo.numero] = (risultati_iterazione, prov_lista)
            else:
                argomenti_risolti = risolvi_argomenti(passo.argomenti)
                esito = esegui_singola_chiamata(passo.strumento, argomenti_risolti)
                if esito is not None:
                    uscite[passo.numero] = esito

        # Composizione testo finale
        linee_testo = list(testo_sintesi)
        if chiamate_negate:
            linee_testo.append("Azioni bloccate dal sistema di permessi:")
            for cn in chiamate_negate:
                # Estrazione ultra-sicura per evitare crash se i campi cambiano nome
                nome = getattr(cn, 'strumento', getattr(cn, 'azione', getattr(cn, 'chiamata', 'Operazione')))
                motivo = getattr(cn, 'motivo', 'Permesso negato')
                linee_testo.append(f"- {nome}: {motivo}")
                
        testo_finale = "\n".join(linee_testo)

        return RispostaAssistente(
            testo=testo_finale,
            piano=piano,
            chiamate_negate=tuple(chiamate_negate)
        )
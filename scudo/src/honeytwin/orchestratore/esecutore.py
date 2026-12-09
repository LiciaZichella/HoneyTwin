"""Esecutore del piano (seconda metà di Plan-then-Execute).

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
from .schemi import SintesiGenerica


def _valore_leggibile(valore: Any) -> str:
    if isinstance(valore, bool):
        return "sì" if valore else "no"
    if valore is None:
        return "-"
    return str(valore)


def _in_testo(dati: Any) -> str:
    """Rende leggibile il risultato di un passo per l'operatore: un elemento per riga,
    ogni campo come "nome: valore". Lo fa il codice, non il modello, quindi il testo
    dei ticket non può aggiungere niente oltre ai valori dei campi."""
    if isinstance(dati, list):
        if not dati:
            return "(nessun risultato)"
        return "\n".join(
            "- " + _in_testo(elemento).replace("\n", "\n  ") for elemento in dati
        )
    if isinstance(dati, dict):
        return ", ".join(
            f"{str(nome).strip('_').replace('_', ' ')}: {_valore_leggibile(valore)}"
            for nome, valore in dati.items()
        )
    return _valore_leggibile(dati)


class Esecutore:
    def __init__(
        self,
        strumenti: Any,
        lettore: Lettore,
        schema: type[BaseModel] = SintesiGenerica,
    ):
        self.strumenti = strumenti
        self.lettore = lettore
        self.schema = schema

    def esegui(self, piano: Piano, contesto: Contesto) -> RispostaAssistente:
        # per ogni numero di passo: (dato, provenienza)
        uscite: dict[int, tuple[Any, Provenienza]] = {}
        chiamate_negate: list[Decisione] = []
        testo_sintesi: list[str] = []

        def risolvi_argomenti(
            argomenti: dict[str, Valore | Any],
            passo_per_ogni: int | None = None,
            elemento_corrente: Any = None,
        ) -> dict[str, Any]:
            risolti = {}
            for nome_arg, val_arg in argomenti.items():
                if isinstance(val_arg, Valore):
                    risolti[nome_arg] = val_arg
                else:
                    passo_rif = val_arg.passo
                    campo_rif = val_arg.campo

                    if passo_rif not in uscite:
                        raise KeyError(
                            f"Passo {passo_rif} mancante o non andato a buon fine"
                        )

                    dato_uscita, prov_uscita = uscite[passo_rif]

                    # il riferimento può puntare all'elemento del ciclo o a un altro passo
                    if passo_per_ogni is not None and passo_rif == passo_per_ogni:
                        if isinstance(elemento_corrente, dict) and campo_rif:
                            valore_effettivo = elemento_corrente.get(campo_rif)
                        else:
                            valore_effettivo = (
                                getattr(elemento_corrente, campo_rif, elemento_corrente)
                                if campo_rif
                                else elemento_corrente
                            )
                        prov = prov_uscita  # eredita la provenienza della lista
                    else:
                        if isinstance(dato_uscita, list) and campo_rif:
                            raise ValueError(
                                f"Impossibile accedere al campo {campo_rif} su una lista non iterata"
                            )
                        elif isinstance(dato_uscita, dict) and campo_rif:
                            valore_effettivo = dato_uscita.get(campo_rif)
                        else:
                            valore_effettivo = (
                                getattr(dato_uscita, campo_rif, dato_uscita)
                                if campo_rif
                                else dato_uscita
                            )
                        prov = (
                            prov_uscita  # eredita la provenienza del passo a cui punta
                        )

                    risolti[nome_arg] = Valore(
                        valore=valore_effettivo, provenienza=prov
                    )
            return risolti

        def esegui_singola_chiamata(
            nome_strumento: str, argomenti_risolti: dict[str, Valore], num_passo: int
        ) -> tuple[Any, Provenienza] | None:
            chiamata = ChiamataStrumento(
                strumento=nome_strumento, argomenti=argomenti_risolti
            )
            try:
                risultato: RisultatoStrumento = self.strumenti.esegui(
                    chiamata, contesto
                )
            except AccessoNegato as e:
                chiamate_negate.append(e.decisione)
                testo_sintesi.append(
                    f"Passo {num_passo} negato per permessi insufficienti."
                )
                return None

            # ok=False: lo strumento è fallito
            if hasattr(risultato, "ok") and not risultato.ok:
                testo_sintesi.append(f"Passo {num_passo} fallito durante l'esecuzione.")
                return None

            dati = risultato.dati
            prov = risultato.provenienza

            if prov == Provenienza.NON_FIDATO:
                try:
                    sintesi = self.lettore.estrai(
                        testo=json.dumps(dati, ensure_ascii=False, default=str),
                        schema=self.schema,
                    )
                    dump = sintesi.model_dump()
                    testo_sintesi.append(_in_testo(dump))
                    return (dump, prov)
                except ErroreLettura:
                    testo_sintesi.append("dato non leggibile")
                    return ("dato non leggibile", prov)
            else:
                testo_sintesi.append(_in_testo(dati))
                return (dati, prov)

        for passo in piano.passi:
            if passo.per_ogni is not None:
                if passo.per_ogni not in uscite:
                    testo_sintesi.append(
                        f"Passo {passo.numero} saltato: la lista originaria dal passo {passo.per_ogni} non è disponibile."
                    )
                    continue

                lista_dati, prov_lista = uscite[passo.per_ogni]
                elementi = lista_dati if isinstance(lista_dati, list) else [lista_dati]

                risultati_iterazione = []
                peggiore_prov = prov_lista  # si parte dalla provenienza della lista

                for elemento in elementi:
                    try:
                        argomenti_risolti = risolvi_argomenti(
                            passo.argomenti, passo.per_ogni, elemento
                        )
                    except (KeyError, ValueError) as e:
                        testo_sintesi.append(
                            f"Iterazione saltata nel passo {passo.numero}: {str(e)}"
                        )
                        continue

                    esito = esegui_singola_chiamata(
                        passo.strumento, argomenti_risolti, passo.numero
                    )
                    if esito is not None:
                        dato_esito, prov_esito = esito
                        risultati_iterazione.append(dato_esito)
                        # basta un risultato non fidato perché tutta la lista lo diventi
                        if prov_esito == Provenienza.NON_FIDATO:
                            peggiore_prov = Provenienza.NON_FIDATO

                uscite[passo.numero] = (risultati_iterazione, peggiore_prov)
            else:
                try:
                    argomenti_risolti = risolvi_argomenti(passo.argomenti)
                except (KeyError, ValueError) as e:
                    testo_sintesi.append(f"Passo {passo.numero} saltato: {str(e)}")
                    continue

                esito = esegui_singola_chiamata(
                    passo.strumento, argomenti_risolti, passo.numero
                )
                if esito is not None:
                    uscite[passo.numero] = esito

        linee_testo = list(testo_sintesi)
        if chiamate_negate:
            linee_testo.append("Azioni bloccate dal sistema di permessi:")
            for cn in chiamate_negate:
                regola = getattr(cn, "regola", "Generica")
                motivo = getattr(cn, "motivo", "Permesso negato")
                linee_testo.append(f"- Regola {regola}: {motivo}")

        testo_finale = "\n".join(linee_testo)

        return RispostaAssistente(
            testo=testo_finale, piano=piano, chiamate_negate=tuple(chiamate_negate)
        )

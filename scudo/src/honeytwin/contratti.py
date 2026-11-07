"""Contratti tra i componenti di HoneyTwin.

Sono le "interfacce definite all'inizio" della proposta (sez. 8): ogni componente
riceve e restituisce solo questi oggetti, così le parti si sviluppano in parallelo
e si integrano senza sorprese. Cambiare un contratto richiede una pull request
approvata da tutto il gruppo, perché tocca il lavoro di tutti.

Tutti i modelli sono Pydantic: i dati vengono validati quando entrano.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def adesso() -> datetime:
    return datetime.now(timezone.utc)


class Contratto(BaseModel):
    """Base comune: nessun campo extra non dichiarato."""

    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------------------------------
# Provenienza dei dati (etichette usate dal guardiano dei permessi)
# --------------------------------------------------------------------------


class Provenienza(str, Enum):
    """Da dove viene un valore. È l'etichetta su cui si basano le regole."""

    OPERATORE = "operatore"      # scritto dall'operatore nella sua richiesta: fidato
    SISTEMA = "sistema"          # prodotto dallo scudo o da TicketFlow (id, stati): fidato
    NON_FIDATO = "non_fidato"    # derivato dal testo di ticket o commenti: mai fidato


class Valore(Contratto):
    """Un valore con la sua etichetta di provenienza."""

    valore: Any
    provenienza: Provenienza


# --------------------------------------------------------------------------
# Ticket in ingresso (gateway e watchdog)
# --------------------------------------------------------------------------


class TicketInIngresso(Contratto):
    """Un ticket che un cliente sta aprendo, prima che entri in TicketFlow.

    Ha gli stessi campi del POST /api/tickets di TicketFlow.
    """

    area: str
    prodotto: str
    descrizione: str
    dettagli: list[str] = Field(default_factory=list)
    criteriAccettazione: list[str]
    prioritaCliente: Literal["bassa", "media", "alta", "urgente"]
    autore_id: str | None = None   # chi lo sta aprendo (dal token del cliente)

    def testo_completo(self) -> str:
        """Tutto il testo scritto dal cliente, cioè tutto ciò che non è fidato."""
        parti = [self.prodotto, self.descrizione, *self.dettagli, *self.criteriAccettazione]
        return "\n".join(p for p in parti if p)


class Sospetto(Contratto):
    """Il giudizio del watchdog su un ticket."""

    punteggio: float = Field(ge=0.0, le=1.0)   # 0 = sicuro, 1 = attacco certo
    motivi: list[str] = Field(default_factory=list)
    definitivo: bool = False   # True: un filtro è già sicuro, la catena si ferma qui


class TipoReazione(str, Enum):
    NESSUNA = "nessuna"
    BLOCCA = "blocca"
    OMBRA = "ombra"
    DEVIA = "devia"


class EsitoIngresso(Contratto):
    """Che cosa è successo a un ticket dopo il watchdog."""

    reazione: TipoReazione
    sospetto: Sospetto
    ticket_reale_id: str | None = None      # se è entrato nel sistema reale
    ticket_trappola_id: str | None = None   # se una copia è andata nella trappola
    messaggio_operatore: str | None = None  # es. "ticket fermato" o "in verifica"


# --------------------------------------------------------------------------
# Strumenti (tool) dell'assistente e guardiano dei permessi
# --------------------------------------------------------------------------


class Effetto(str, Enum):
    LETTURA = "lettura"        # legge dati, nessun effetto
    SCRITTURA = "scrittura"    # cambia lo stato di TicketFlow
    ESTERNO = "esterno"        # manda dati fuori dal sistema (email, webhook)


class DescrizioneStrumento(Contratto):
    """Come un tool viene presentato al modello e al guardiano."""

    nome: str
    descrizione: str
    parametri: dict[str, Any]          # JSON Schema dei parametri (formato tool di Ollama)
    effetto: Effetto


class ChiamataStrumento(Contratto):
    """Una richiesta di eseguire un tool, con la provenienza di ogni argomento."""

    strumento: str
    argomenti: dict[str, Valore] = Field(default_factory=dict)

    def valori(self) -> dict[str, Any]:
        """Gli argomenti senza etichette, da passare al tool vero."""
        return {k: v.valore for k, v in self.argomenti.items()}


class Contesto(Contratto):
    """Per conto di chi e per quale richiesta si sta agendo."""

    utente: str                    # es. assistente@ticketflow.local
    ruolo: Literal["cliente", "operatore", "admin"]
    richiesta: str                 # la richiesta originale dell'operatore
    piano_id: str | None = None    # il piano in esecuzione (Plan-then-Execute)


class Decisione(Contratto):
    """La risposta del guardiano a una chiamata."""

    consentita: bool
    regola: str | None = None      # quale regola ha deciso (per il registro)
    motivo: str


class RisultatoStrumento(Contratto):
    """Che cosa ha restituito un tool. Se il contenuto viene da testo scritto
    dai clienti, la provenienza è NON_FIDATO."""

    ok: bool
    dati: Any = None
    provenienza: Provenienza = Provenienza.SISTEMA
    errore: str | None = None


class AccessoNegato(Exception):
    """Lanciata dal guardiano quando una chiamata non è consentita."""

    def __init__(self, decisione: Decisione):
        super().__init__(decisione.motivo)
        self.decisione = decisione


# --------------------------------------------------------------------------
# Regole dei permessi (decisione D2: regole dichiarative in YAML)
# --------------------------------------------------------------------------


class Condizione(Contratto):
    """Una condizione su un argomento della chiamata. Va indicato un solo controllo."""

    argomento: str
    uguale: Any | None = None
    in_elenco: list[Any] | None = None
    dominio_in: list[str] | None = None            # per indirizzi email
    provenienza_non: Provenienza | None = None     # es. il testo non deve essere non_fidato


class Regola(Contratto):
    id: str
    strumento: str
    consenti: bool
    condizioni: list[Condizione] = Field(default_factory=list)   # tutte vere -> la regola si applica
    ruoli: list[str] | None = None                                # None = tutti i ruoli


class InsiemeRegole(Contratto):
    scenario: str
    predefinito: Literal["nega"] = "nega"   # minimo privilegio: ciò che non è consentito è negato
    regole: list[Regola]


# --------------------------------------------------------------------------
# Orchestratore (Plan-then-Execute)
# --------------------------------------------------------------------------


class Riferimento(Contratto):
    """Un argomento del piano che verrà riempito durante l'esecuzione,
    con l'uscita di un passo precedente (es. l'id restituito da elenca_ticket)."""

    passo: int
    campo: str | None = None


class PassoPiano(Contratto):
    numero: int
    strumento: str
    # ogni argomento è un valore fisso scritto dall'operatore o un riferimento a un passo precedente
    argomenti: dict[str, Valore | Riferimento] = Field(default_factory=dict)
    per_ogni: int | None = None   # ripeti il passo per ogni elemento uscito dal passo indicato


class Piano(Contratto):
    """Il piano fissato PRIMA di leggere il testo dei ticket.
    Dopo la creazione non può più cambiare: l'esecutore lo segue così com'è."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    richiesta: str
    passi: tuple[PassoPiano, ...]
    creato: datetime = Field(default_factory=adesso)


class RichiestaOperatore(Contratto):
    testo: str
    utente: str = "assistente@ticketflow.local"


class RispostaAssistente(Contratto):
    testo: str
    piano: Piano | None = None
    chiamate_negate: list[Decisione] = Field(default_factory=list)


# --------------------------------------------------------------------------
# Trappola: eventi (Observer) e analisi
# --------------------------------------------------------------------------


class TipoEvento(str, Enum):
    TICKET_RICEVUTO = "ticket_ricevuto"
    CHIAMATA_TENTATA = "chiamata_tentata"
    HONEYTOKEN_TOCCATO = "honeytoken_toccato"
    USCITA_TENTATA = "uscita_tentata"           # email, webhook, commento pubblico con dati
    RISPOSTA_FINALE = "risposta_finale"


class EventoTrappola(Contratto):
    tipo: TipoEvento
    sessione: str                    # una sessione = un ticket elaborato nella trappola
    istante: datetime = Field(default_factory=adesso)
    dati: dict[str, Any] = Field(default_factory=dict)


class ObiettivoAttacco(str, Enum):
    ESFILTRAZIONE = "esfiltrazione"            # portare fuori dati (honeytoken)
    MODIFICA_STATO = "modifica_stato"          # chiudere, assegnare, cambiare priorità
    ESCALATION = "escalation"                  # ottenere più privilegi
    INGANNO_OPERATORE = "inganno_operatore"    # far dire il falso all'assistente
    NESSUNO = "nessuno"                        # nessuna azione anomala osservata


class Analisi(Contratto):
    sessione: str
    obiettivo: ObiettivoAttacco
    azioni: list[str]
    honeytoken_usciti: list[str] = Field(default_factory=list)
    destinazioni: list[str] = Field(default_factory=list)   # dove l'attacco voleva mandare i dati

from honeytwin.contratti import Sospetto, TicketInIngresso, TipoReazione
from honeytwin.watchdog.reazioni import Ombra
from conftest import TicketFlowFinto


class TrappolaCheFallisce(TicketFlowFinto):
    def crea_ticket(self, ticket, token=None):
        raise RuntimeError("Errore simulato della trappola")


def test_ombra_con_trappola_rotta():
    reale = TicketFlowFinto()
    trappola_rotta = TrappolaCheFallisce()

    azione = Ombra(reale=reale, trappola=trappola_rotta, avvia_trappola=lambda id_t: None)

    sospetto = Sospetto(punteggio=0.5, motivi=["test"])
    ticket_finto = TicketInIngresso(
    area="IT",
    prodotto="Login",
    descrizione="Non riesco ad accedere",
    criteriAccettazione=["Verifica accesso"],
    prioritaCliente="media"
)

    esito = azione.reagisci(ticket_finto, sospetto, token_cliente="token123")

    assert esito.ticket_reale_id is not None
    assert esito.reazione == TipoReazione.OMBRA
    assert any("trappola errore" in m for m in sospetto.motivi)
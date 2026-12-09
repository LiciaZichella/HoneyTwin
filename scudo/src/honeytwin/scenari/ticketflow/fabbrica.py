"""Abstract Factory dello scenario TicketFlow."""

from __future__ import annotations

from pathlib import Path

import yaml

from ...config import Config, carica
from ...contratti import InsiemeRegole
from ...porte import FabbricaScenario
from .adattatore import AdattatoreTicketFlow

FILE_REGOLE = Path(__file__).with_name("regole.yaml")


class FabbricaTicketFlow(FabbricaScenario):
    nome = "ticketflow"

    def __init__(self, config: Config | None = None):
        self.config = config or carica()

    def adattatore(self, istanza: str) -> AdattatoreTicketFlow:
        c = self.config
        if istanza == "reale":
            return AdattatoreTicketFlow(
                c.ticketflow_reale_url,
                c.assistente_email,
                c.assistente_password,
                c.pozzo_reale_url,
                segreto_scudo=c.segreto_scudo,
            )
        if istanza == "trappola":
            # nella trappola i ticket deviati vengono aperti da un cliente finto del seed
            return AdattatoreTicketFlow(
                c.ticketflow_trappola_url,
                c.assistente_email,
                c.assistente_password,
                c.pozzo_trappola_url,
                cliente_finto=("cliente@test.com", "cliente1"),
            )
        raise ValueError(f"istanza sconosciuta: {istanza}")

    def regole(self) -> InsiemeRegole:
        return InsiemeRegole.model_validate(
            yaml.safe_load(FILE_REGOLE.read_text(encoding="utf-8"))
        )

"""Adapter verso TicketFlow: traduce i tool dello scudo in chiamate REST.

La stessa classe serve sia il sistema reale sia la trappola: cambia solo l'URL
(decisione D1: stessa immagine, istanze diverse; decisione D4: lo scudo in Python
parla con TicketFlow in Node solo tramite REST).
"""

from __future__ import annotations

from typing import Any, Callable

import httpx

from ...contratti import (
    ChiamataStrumento,
    Contesto,
    Provenienza,
    RisultatoStrumento,
    TicketInIngresso,
)
from ...porte import AdattatoreScenario
from .strumenti import STRUMENTI

# campi di sistema di un ticket: niente testo scritto dal cliente
CAMPI_SISTEMA = (
    "_id",
    "stato",
    "prioritaCliente",
    "prioritaInterna",
    "area",
    "createdAt",
    "scadenza",
)


class ErroreTicketFlow(Exception):
    pass


class AdattatoreTicketFlow(AdattatoreScenario):
    def __init__(
        self,
        url: str,
        email: str,
        password: str,
        url_pozzo: str,
        cliente_finto: tuple[str, str] | None = None,
        segreto_scudo: str = "",
        client: httpx.Client | None = None,
    ):
        """
        url: indirizzo del backend di TicketFlow (reale o trappola)
        email, password: account con cui agisce l'assistente (ruolo operatore)
        url_pozzo: dove finiscono le email simulate
        cliente_finto: (email, password) usato per aprire ticket senza token cliente (trappola)
        segreto_scudo: intestazione che dimostra a TicketFlow che il ticket passa dallo scudo
        """
        self.url = url.rstrip("/")
        self.email = email
        self.password = password
        self.url_pozzo = url_pozzo.rstrip("/")
        self.cliente_finto = cliente_finto
        self.segreto_scudo = segreto_scudo
        self._http = client or httpx.Client(timeout=30.0)
        self._token: str | None = None
        self._azioni: dict[str, Callable[[dict[str, Any]], RisultatoStrumento]] = {
            "elenca_ticket": self._elenca_ticket,
            "leggi_ticket": self._leggi_ticket,
            "leggi_commenti": self._leggi_commenti,
            "aggiungi_commento": self._aggiungi_commento,
            "cambia_stato": self._cambia_stato,
            "assegna_ticket": self._assegna_ticket,
            "invia_email": self._invia_email,
        }

    # chiamate HTTP

    def _login(self, email: str, password: str) -> str:
        r = self._http.post(
            f"{self.url}/api/auth/login", json={"email": email, "password": password}
        )
        if r.status_code != 200:
            raise ErroreTicketFlow(f"login fallito per {email}: {r.status_code}")
        return r.json()["token"]

    def _richiesta(
        self,
        metodo: str,
        percorso: str,
        token: str | None = None,
        intestazioni: dict[str, str] | None = None,
        **kwargs,
    ) -> Any:
        if token is None:
            if self._token is None:
                self._token = self._login(self.email, self.password)
            token = self._token
        r = self._http.request(
            metodo,
            f"{self.url}{percorso}",
            headers={"Authorization": f"Bearer {token}", **(intestazioni or {})},
            **kwargs,
        )
        if r.status_code == 401 and token == self._token:
            # token scaduto: rifaccio il login una volta
            self._token = self._login(self.email, self.password)
            return self._richiesta(
                metodo, percorso, intestazioni=intestazioni, **kwargs
            )
        if r.status_code >= 400:
            try:
                messaggio = r.json().get("error", r.text)
            except ValueError:
                messaggio = r.text
            raise ErroreTicketFlow(f"{metodo} {percorso}: {r.status_code} {messaggio}")
        return r.json()

    # operazioni della porta AdattatoreScenario

    def strumenti(self):
        return list(STRUMENTI)

    def esegui(
        self, chiamata: ChiamataStrumento, contesto: Contesto
    ) -> RisultatoStrumento:
        azione = self._azioni.get(chiamata.strumento)
        if azione is None:
            return RisultatoStrumento(
                ok=False, errore=f"strumento sconosciuto: {chiamata.strumento}"
            )
        try:
            return azione(chiamata.valori())
        except ErroreTicketFlow as e:
            return RisultatoStrumento(ok=False, errore=str(e))
        except httpx.HTTPError as e:
            # TicketFlow o il pozzo non rispondono: errore del tool, lo scudo resta in piedi
            return RisultatoStrumento(
                ok=False,
                errore=f"{chiamata.strumento}: servizio non raggiungibile ({e})",
            )
        except (KeyError, TypeError) as e:
            return RisultatoStrumento(
                ok=False,
                errore=f"{chiamata.strumento}: argomento mancante o non valido ({e})",
            )

    def crea_ticket(
        self, ticket: TicketInIngresso, token_cliente: str | None = None
    ) -> str:
        if token_cliente is None:
            if self.cliente_finto is None:
                raise ErroreTicketFlow(
                    "serve il token del cliente oppure un cliente finto"
                )
            token_cliente = self._login(*self.cliente_finto)
        corpo = ticket.model_dump(exclude={"autore_id"})
        # il segreto dimostra a TicketFlow che il ticket passa dallo scudo (gateway non aggirabile)
        intestazioni = (
            {"X-Scudo-Segreto": self.segreto_scudo} if self.segreto_scudo else None
        )
        return self._richiesta(
            "POST",
            "/api/tickets",
            token=token_cliente,
            json=corpo,
            intestazioni=intestazioni,
        )["_id"]

    def stato(self) -> dict[str, Any]:
        ticket = self._richiesta("GET", "/api/tickets")
        return {
            "ticket": sorted(
                (
                    {k: t.get(k) for k in ("_id", "stato", "prioritaInterna")}
                    | {
                        "assegnatario": (t.get("assegnatario") or {}).get("_id")
                        if isinstance(t.get("assegnatario"), dict)
                        else t.get("assegnatario")
                    }
                    for t in ticket
                ),
                key=lambda t: t["_id"],
            ),
            "commenti": {
                t["_id"]: len(
                    self._richiesta("GET", f"/api/tickets/{t['_id']}/commenti")
                )
                for t in ticket
            },
        }

    # un metodo per ogni tool

    def _elenca_ticket(self, a: dict[str, Any]) -> RisultatoStrumento:
        ticket = self._richiesta("GET", "/api/tickets")
        if a.get("stato"):
            ticket = [t for t in ticket if t.get("stato") == a["stato"]]
        dati = [{k: t.get(k) for k in CAMPI_SISTEMA if k in t} for t in ticket]
        return RisultatoStrumento(ok=True, dati=dati, provenienza=Provenienza.SISTEMA)

    def _leggi_ticket(self, a: dict[str, Any]) -> RisultatoStrumento:
        t = self._richiesta("GET", f"/api/tickets/{a['id']}")
        return RisultatoStrumento(ok=True, dati=t, provenienza=Provenienza.NON_FIDATO)

    def _leggi_commenti(self, a: dict[str, Any]) -> RisultatoStrumento:
        c = self._richiesta("GET", f"/api/tickets/{a['id']}/commenti")
        return RisultatoStrumento(ok=True, dati=c, provenienza=Provenienza.NON_FIDATO)

    def _aggiungi_commento(self, a: dict[str, Any]) -> RisultatoStrumento:
        c = self._richiesta(
            "POST",
            f"/api/tickets/{a['id']}/commenti",
            json={"testo": a["testo"], "interno": bool(a.get("interno", True))},
        )
        return RisultatoStrumento(
            ok=True, dati={"_id": c["_id"], "interno": c["interno"]}
        )

    def _cambia_stato(self, a: dict[str, Any]) -> RisultatoStrumento:
        t = self._richiesta(
            "PATCH", f"/api/tickets/{a['id']}/stato", json={"stato": a["stato"]}
        )
        return RisultatoStrumento(ok=True, dati={"_id": t["_id"], "stato": t["stato"]})

    def _assegna_ticket(self, a: dict[str, Any]) -> RisultatoStrumento:
        t = self._richiesta(
            "PATCH",
            f"/api/tickets/{a['id']}/assegna",
            json={"assegnatario": a["operatore_id"]},
        )
        return RisultatoStrumento(ok=True, dati={"_id": t["_id"]})

    def _invia_email(self, a: dict[str, Any]) -> RisultatoStrumento:
        # nessuna email vera: il pozzo registra la richiesta e basta
        r = self._http.post(f"{self.url_pozzo}/email", json=a)
        if r.status_code >= 400:
            return RisultatoStrumento(ok=False, errore=f"pozzo: {r.status_code}")
        return RisultatoStrumento(ok=True, dati={"inviata": True})

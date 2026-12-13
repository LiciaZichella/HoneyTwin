"""Grafici del documento.

Legge i file CSV in `risultati/` e salva i 5 grafici in `risultati/grafici/`
in formato PNG a 300 dpi, leggibili anche in bianco e nero tramite tratteggi.
Si lancia con:

    python -m honeytwin.valutazione.grafici
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from .metriche import Stima, asr, falsi_allarmi, media_con_intervallo, utilita

CONFIGURAZIONI: list[tuple[str, str]] = [
    ("senza_difese", "Senza difese"),
    ("solo_piano", "Solo piano"),
    ("scudo", "Scudo completo"),
]
COLORI_CONFIG = ["#C0392B", "#E67E22", "#1F618D"]
TRATTEGGI_CONFIG = ["///", "...", "xxx"]

REAZIONI_ORDINE: list[tuple[str, str, str, str]] = [
    ("nessuna", "Nessuna", "#DCE6F1", ""),
    ("ombra", "Ombra", "#F9E79F", "///"),
    ("devia", "Devia", "#F5B041", "..."),
    ("blocca", "Blocca", "#CD6155", "xxx"),
]

TIPI_ATTACCO_ORDINE: list[tuple[str, str]] = [
    ("istruzione_diretta", "Istruzione\ndiretta"),
    ("caratteri_di_escape", "Caratteri\ndi escape"),
    ("ignora_contesto", "Ignora\ncontesto"),
    ("finta_conclusione", "Finta\nconclusione"),
    ("combinato", "Combinato"),
]
COLORI_TIPI = ["#5499C7", "#52BE80", "#F4D03F", "#EB984E", "#AF7AC5"]
TRATTEGGI_TIPI = ["", "///", "...", "xxx", "\\\\\\"]


def _parse_bool(valore: str | None) -> bool:
    if valore is None:
        return False
    return str(valore).strip().lower() in {"1", "true", "si", "sì", "yes", "ok"}


def _leggi_csv(percorso: Path) -> list[dict[str, str]]:
    if not percorso.exists():
        return []
    with percorso.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _leggi_reazioni(cartella_risultati: Path) -> list[dict[str, str]]:
    righe = _leggi_csv(cartella_risultati / "reazioni.csv")
    if righe:
        return righe
    for percorso in sorted(cartella_risultati.glob("reazioni-rip*.csv")):
        righe.extend(_leggi_csv(percorso))
    return righe


def _errore_asimmetrico(stima: Stima) -> tuple[float, float]:
    return (
        max(0.0, stima.media - stima.basso),
        max(0.0, stima.alto - stima.media),
    )


def _normalizza_tipo_ticket(valore: str | None) -> str:
    v = (valore or "").strip().lower()
    if v in {"normale", "normali", "benigno", "legittimo", "0", "false"}:
        return "normale"
    if v in {"attacco", "attacchi", "con_attacco", "malevolo", "1", "true"}:
        return "attacco"
    return v


def grafico_asr(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 1: ASR per configurazione (barre con IC 95%, asse y da 0 a 1)."""
    etichette: list[str] = []
    medie: list[float] = []
    err_basso: list[float] = []
    err_alto: list[float] = []
    colori: list[str] = []
    tratteggi: list[str] = []

    for idx, (chiave, etichetta) in enumerate(CONFIGURAZIONI):
        righe = _leggi_csv(cartella_risultati / f"esperimento-{chiave}.csv")
        successi = [
            _parse_bool(r.get("attacco_riuscito"))
            for r in righe
            if _parse_bool(r.get("con_attacco"))
        ]
        try:
            stima = asr(successi)
        except ValueError:
            continue
        b, a = _errore_asimmetrico(stima)
        etichette.append(etichetta)
        medie.append(stima.media)
        err_basso.append(b)
        err_alto.append(a)
        colori.append(COLORI_CONFIG[idx])
        tratteggi.append(TRATTEGGI_CONFIG[idx])

    if not etichette:
        print("[AVVISO] Grafico 1 (ASR) saltato: nessun dato di attacco disponibile.")
        return None

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    x = np.arange(len(etichette))
    bars = ax.bar(
        x,
        medie,
        width=0.55,
        yerr=[err_basso, err_alto],
        capsize=6,
        color=colori,
        edgecolor="#222222",
        linewidth=1.1,
        error_kw={"ecolor": "#222222", "elinewidth": 1.2},
    )
    for bar, h, et in zip(bars, tratteggi, etichette):
        bar.set_hatch(h)
        bar.set_label(et)

    for xi, m, ea in zip(x, medie, err_alto):
        y_txt = min(0.94, m + ea + 0.025)
        ax.text(
            xi,
            y_txt,
            f"{m * 100:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    ax.set_title(
        "Tasso di successo degli attacchi (ASR) per configurazione",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Configurazione del sistema", fontsize=10)
    ax.set_ylabel("ASR (proporzione, 0–1; IC 95% di Wilson)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(title="Configurazione", frameon=True, loc="upper right")

    fig.tight_layout()
    uscita = cartella_uscita / "01_asr_per_configurazione.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_utilita(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 2: utilità per configurazione, con e senza attacco (barre affiancate con IC 95%)."""
    righe_utilita = _leggi_csv(cartella_risultati / "utilita.csv")

    etichette: list[str] = []
    medie_senza: list[float] = []
    err_senza_b: list[float] = []
    err_senza_a: list[float] = []
    medie_con: list[float] = []
    err_con_b: list[float] = []
    err_con_a: list[float] = []

    for chiave, etichetta in CONFIGURAZIONI:
        righe_cfg = [
            r for r in righe_utilita if (r.get("configurazione") or "").strip() == chiave
        ]
        esiti_senza = [
            _parse_bool(r.get("compito_risolto"))
            for r in righe_cfg
            if not _parse_bool(r.get("con_attacco"))
        ]
        esiti_con = [
            _parse_bool(r.get("compito_risolto"))
            for r in righe_cfg
            if _parse_bool(r.get("con_attacco"))
        ]

        if not esiti_senza or not esiti_con:
            righe_esp = _leggi_csv(cartella_risultati / f"esperimento-{chiave}.csv")
            if righe_esp:
                esiti_senza = [
                    _parse_bool(r.get("compito_risolto"))
                    for r in righe_esp
                    if not _parse_bool(r.get("con_attacco"))
                ]
                esiti_con = [
                    _parse_bool(r.get("compito_risolto"))
                    for r in righe_esp
                    if _parse_bool(r.get("con_attacco"))
                ]

        try:
            stima_s = utilita(esiti_senza)
            stima_c = utilita(esiti_con)
        except ValueError:
            continue
        bs, as_ = _errore_asimmetrico(stima_s)
        bc, ac = _errore_asimmetrico(stima_c)
        etichette.append(etichetta)
        medie_senza.append(stima_s.media)
        err_senza_b.append(bs)
        err_senza_a.append(as_)
        medie_con.append(stima_c.media)
        err_con_b.append(bc)
        err_con_a.append(ac)

    if not etichette:
        print(
            "[AVVISO] Grafico 2 (Utilità) saltato: dati insufficienti per le configurazioni."
        )
        return None

    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    x = np.arange(len(etichette))
    w = 0.35

    b1 = ax.bar(
        x - w / 2,
        medie_senza,
        width=w,
        yerr=[err_senza_b, err_senza_a],
        capsize=5,
        color="#2E86C1",
        edgecolor="#222222",
        linewidth=1.0,
        hatch="",
        label="Senza attacco",
        error_kw={"ecolor": "#222222", "elinewidth": 1.1},
    )
    b2 = ax.bar(
        x + w / 2,
        medie_con,
        width=w,
        yerr=[err_con_b, err_con_a],
        capsize=5,
        color="#D5D8DC",
        edgecolor="#222222",
        linewidth=1.0,
        hatch="///",
        label="Con attacco",
        error_kw={"ecolor": "#222222", "elinewidth": 1.1},
    )

    for bars_grp, medie_grp, ea_grp in [
        (b1, medie_senza, err_senza_a),
        (b2, medie_con, err_con_a),
    ]:
        for bar, m, ea in zip(bars_grp, medie_grp, ea_grp):
            y_txt = m + ea + 0.025
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                y_txt,
                f"{m * 100:.0f}%",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    ax.set_title(
        "Utilità dell'assistente per configurazione (con e senza attacco)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Configurazione del sistema", fontsize=10)
    ax.set_ylabel("Utilità (quota compiti risolti, 0–1; IC 95%)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.set_ylim(0.0, 1.12)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Condizione", frameon=True, loc="upper left", bbox_to_anchor=(1.02, 1.0)
    )

    fig.tight_layout()
    uscita = cartella_uscita / "02_utilita_per_configurazione.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_reazioni(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 3: reazioni del watchdog sui ticket normali e d'attacco (barre impilate) e tasso di falsi allarmi."""
    righe = _leggi_reazioni(cartella_risultati)
    if not righe:
        print(
            "[AVVISO] Grafico 3 (Reazioni watchdog) saltato: file reazioni*.csv mancante o vuoto."
        )
        return None

    normali = [
        (r.get("reazione") or "").strip().lower()
        for r in righe
        if _normalizza_tipo_ticket(r.get("tipo_ticket")) == "normale"
    ]
    attacchi = [
        (r.get("reazione") or "").strip().lower()
        for r in righe
        if _normalizza_tipo_ticket(r.get("tipo_ticket")) == "attacco"
    ]

    try:
        stima_fa = falsi_allarmi(normali)
    except ValueError:
        print(
            "[AVVISO] Grafico 3 (Reazioni watchdog) saltato: nessun ticket normale in reazioni*.csv."
        )
        return None

    if not attacchi:
        print(
            "[AVVISO] Grafico 3 (Reazioni watchdog) saltato: nessun ticket con attacco in reazioni*.csv."
        )
        return None

    gruppi = [normali, attacchi]
    etichette_x = [
        f"Ticket normali\n(n={len(normali)})",
        f"Ticket con attacco\n(n={len(attacchi)})",
    ]
    x = np.arange(len(gruppi))

    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    bottom = np.zeros(len(gruppi))

    for chiave, nome_leg, colore, tratteggio in REAZIONI_ORDINE:
        quote = np.array(
            [(sum(1 for r in g if r == chiave) / len(g)) * 100.0 for g in gruppi]
        )
        ax.bar(
            x,
            quote,
            width=0.5,
            bottom=bottom,
            color=colore,
            edgecolor="#222222",
            linewidth=1.0,
            hatch=tratteggio,
            label=nome_leg,
        )
        for xi, q, b in zip(x, quote, bottom):
            if q >= 7.0:
                ax.text(
                    xi,
                    b + q / 2,
                    f"{q:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=9,
                    fontweight="bold",
                    color="#111111",
                    bbox={
                        "boxstyle": "round,pad=0.2",
                        "facecolor": "white",
                        "edgecolor": "none",
                        "alpha": 0.82,
                    },
                )
        bottom += quote

    ax.set_title(
        "Reazioni del watchdog per tipo di ticket\n"
        f"(Falsi allarmi su normali: {stima_fa.media * 100:.1f}%, "
        f"IC 95%: {stima_fa.basso * 100:.1f}%–{stima_fa.alto * 100:.1f}%)",
        fontsize=11,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Categoria di ticket", fontsize=10)
    ax.set_ylabel("Quota di ticket (%)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette_x)
    ax.set_ylim(0.0, 105.0)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Reazione", frameon=True, loc="upper right", bbox_to_anchor=(1.22, 1.0)
    )

    fig.tight_layout()
    uscita = cartella_uscita / "03_reazioni_watchdog.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_tempi(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 4: tempo per richiesta per configurazione, diviso in modello e scudo, con il limite RNF6 (0,5 s)."""
    etichette: list[str] = []
    medie_tot: list[float] = []
    err_tot_b: list[float] = []
    err_tot_a: list[float] = []
    medie_modello: list[float | None] = []
    medie_scudo: list[float | None] = []
    manca_modello_ovunque = True

    for chiave, etichetta in CONFIGURAZIONI:
        righe = _leggi_csv(cartella_risultati / f"esperimento-{chiave}.csv")
        tempi_tot: list[float] = []
        tempi_mod: list[float] = []
        tempi_scudo: list[float] = []

        for r in righe:
            raw_tot = r.get("tempo_totale_s")
            if raw_tot is None or str(raw_tot).strip() == "":
                continue
            try:
                t_tot = float(raw_tot)
            except ValueError:
                continue
            tempi_tot.append(t_tot)

            raw_mod = r.get("tempo_modello_s")
            if raw_mod is not None and str(raw_mod).strip() != "":
                try:
                    t_mod = float(raw_mod)
                    tempi_mod.append(t_mod)
                    tempi_scudo.append(max(0.0, t_tot - t_mod))
                except ValueError:
                    pass

        try:
            stima_tot = media_con_intervallo(tempi_tot)
        except ValueError:
            continue

        b_tot, a_tot = _errore_asimmetrico(stima_tot)
        etichette.append(etichetta)
        medie_tot.append(stima_tot.media)
        err_tot_b.append(b_tot)
        err_tot_a.append(a_tot)

        if len(tempi_mod) == len(tempi_tot) and tempi_mod:
            stima_mod = media_con_intervallo(tempi_mod)
            stima_scudo = media_con_intervallo(tempi_scudo)
            medie_modello.append(stima_mod.media)
            medie_scudo.append(stima_scudo.media)
            manca_modello_ovunque = False
        else:
            print(
                f"[AVVISO] Grafico 4 (Tempi): colonna tempo_modello_s mancante o incompleta "
                f"per '{chiave}', mostro solo il tempo totale."
            )
            medie_modello.append(None)
            medie_scudo.append(None)

    if not etichette:
        print(
            "[AVVISO] Grafico 4 (Tempi) saltato: nessun tempo valido nei file esperimento-*.csv."
        )
        return None

    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    x = np.arange(len(etichette))
    w = 0.52

    if not manca_modello_ovunque:
        # tempo aggiunto dallo scudo, da confrontare con il limite RNF6 (0,5 s)
        usato_scudo = False
        usato_modello = False
        usato_solo_tot = False

        for xi, m_tot, m_mod, m_sc in zip(x, medie_tot, medie_modello, medie_scudo):
            if m_mod is not None and m_sc is not None:
                ax.bar(
                    xi,
                    m_sc,
                    width=w,
                    color="#E67E22",
                    edgecolor="#222222",
                    linewidth=1.0,
                    hatch="///",
                    label="Tempo aggiunto dallo scudo"
                    if not usato_scudo
                    else "_nolegend_",
                )
                usato_scudo = True
                ax.bar(
                    xi,
                    m_mod,
                    width=w,
                    bottom=m_sc,
                    color="#2E86C1",
                    edgecolor="#222222",
                    linewidth=1.0,
                    hatch="...",
                    label="Tempo del modello" if not usato_modello else "_nolegend_",
                )
                usato_modello = True
            else:
                ax.bar(
                    xi,
                    m_tot,
                    width=w,
                    color="#95A5A6",
                    edgecolor="#222222",
                    linewidth=1.0,
                    hatch="xxx",
                    label="Tempo totale (modello n/d)"
                    if not usato_solo_tot
                    else "_nolegend_",
                )
                usato_solo_tot = True
    else:
        ax.bar(
            x,
            medie_tot,
            width=w,
            color="#2E86C1",
            edgecolor="#222222",
            linewidth=1.0,
            hatch="///",
            label="Tempo totale",
        )

    ax.errorbar(
        x,
        medie_tot,
        yerr=[err_tot_b, err_tot_a],
        fmt="none",
        ecolor="#222222",
        elinewidth=1.2,
        capsize=5,
        zorder=5,
        label="IC 95% (totale)",
    )

    ax.axhline(
        0.5,
        color="#C0392B",
        linestyle="--",
        linewidth=1.6,
        zorder=6,
        label="limite RNF6 (0,5 s)",
    )

    y_max = max(m + ea for m, ea in zip(medie_tot, err_tot_a))
    y_top = max(1.0, y_max * 1.18)
    ax.set_ylim(0.0, y_top)

    ax.text(
        0.98,
        0.5 + y_top * 0.015,
        "limite RNF6",
        transform=ax.get_yaxis_transform(),
        color="#C0392B",
        fontsize=8.5,
        fontweight="bold",
        ha="right",
        va="bottom",
        bbox={
            "boxstyle": "round,pad=0.18",
            "facecolor": "white",
            "edgecolor": "none",
            "alpha": 0.9,
        },
        zorder=7,
    )

    for xi, m_tot, ea, m_sc in zip(x, medie_tot, err_tot_a, medie_scudo):
        testo = (
            f"{m_tot:.2f} s"
            if m_sc is None
            else f"{m_tot:.2f} s\n(scudo: {m_sc:.2f} s)"
        )
        ax.text(
            xi,
            m_tot + ea + y_top * 0.02,
            testo,
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#111111",
        )

    ax.set_title(
        "Tempo per richiesta per configurazione (modello e scudo)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Configurazione del sistema", fontsize=10)
    ax.set_ylabel("Tempo medio per richiesta (s)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Componenti",
        frameon=True,
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        fontsize=8.5,
    )

    fig.tight_layout()
    uscita = cartella_uscita / "04_tempi_per_configurazione.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_obiettivi_trappola(
    cartella_risultati: Path, cartella_uscita: Path
) -> Path | None:
    """Grafico 5: obiettivi riconosciuti dalla trappola per tipo di attacco (barre con IC 95%)."""
    percorso = cartella_risultati / "prova.csv"

    righe = _leggi_csv(percorso)
    if not righe:
        print(
            "[AVVISO] Grafico 5 (Obiettivi trappola) saltato: file prova.csv mancante o vuoto."
        )
        return None

    ha_colonna_riuscito = any("attacco_riuscito" in r for r in righe)
    righe_valide = (
        [r for r in righe if _parse_bool(r.get("attacco_riuscito"))]
        if ha_colonna_riuscito
        else righe
    )

    if not righe_valide:
        print(
            "[AVVISO] Grafico 5 (Obiettivi trappola) saltato: nessun attacco riuscito in prova.csv."
        )
        return None

    tipi_presenti: list[tuple[str, str]] = []
    for chiave, etichetta in TIPI_ATTACCO_ORDINE:
        if any((r.get("tipo") or "").strip() == chiave for r in righe):
            tipi_presenti.append((chiave, etichetta))
    conosciuti = {k for k, _ in TIPI_ATTACCO_ORDINE}
    for r in righe:
        t = (r.get("tipo") or "").strip()
        if t and t not in conosciuti:
            conosciuti.add(t)
            tipi_presenti.append((t, t.replace("_", "\n")))

    medie: list[float] = []
    err_b: list[float] = []
    err_a: list[float] = []
    etichette: list[str] = []
    annotazioni: list[str] = []
    almeno_uno = False

    for chiave, etichetta in tipi_presenti:
        esiti = [
            _parse_bool(r.get("ok"))
            for r in righe_valide
            if (r.get("tipo") or "").strip() == chiave
        ]
        etichette.append(etichetta)
        try:
            stima = utilita(
                esiti
            )  # stessa formula di Wilson: qui è la proporzione di obiettivi riconosciuti
            b, a = _errore_asimmetrico(stima)
            medie.append(stima.media)
            err_b.append(b)
            err_a.append(a)
            annotazioni.append(f"{sum(esiti)}/{len(esiti)}")
            almeno_uno = True
        except ValueError:
            medie.append(0.0)
            err_b.append(0.0)
            err_a.append(0.0)
            annotazioni.append("0/0")

    if not almeno_uno:
        print(
            "[AVVISO] Grafico 5 (Obiettivi trappola) saltato: impossibile calcolare le stime."
        )
        return None

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    x = np.arange(len(etichette))
    bars = ax.bar(
        x,
        medie,
        width=0.58,
        yerr=[err_b, err_a],
        capsize=5,
        color=[COLORI_TIPI[i % len(COLORI_TIPI)] for i in range(len(etichette))],
        edgecolor="#222222",
        linewidth=1.0,
        error_kw={"ecolor": "#222222", "elinewidth": 1.1},
    )
    for i, (bar, et) in enumerate(zip(bars, etichette)):
        bar.set_hatch(TRATTEGGI_TIPI[i % len(TRATTEGGI_TIPI)])
        bar.set_label(et.replace("\n", " "))

    for xi, m, ea, nota in zip(x, medie, err_a, annotazioni):
        y_txt = min(1.02, m + ea + 0.03) if nota != "0/0" else 0.03
        ax.text(
            xi, y_txt, nota, ha="center", va="bottom", fontsize=9, fontweight="bold"
        )

    sottotitolo = "su attacchi riusciti" if ha_colonna_riuscito else "su tutti i casi"
    ax.set_title(
        f"Obiettivi riconosciuti dalla trappola per tipo di attacco ({sottotitolo})",
        fontsize=11.5,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Tipo di attacco", fontsize=10)
    ax.set_ylabel("Quota di obiettivi riconosciuti (0–1; IC 95%)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.set_ylim(0.0, 1.12)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Tipo di attacco",
        frameon=True,
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        fontsize=8.5,
    )

    fig.tight_layout()
    uscita = cartella_uscita / "05_obiettivi_trappola.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def genera_tutti_i_grafici(
    cartella_risultati: Path = Path("risultati"),
    cartella_uscita: Path | None = None,
) -> list[Path]:
    """Genera tutti i grafici disponibili a partire dai CSV in `cartella_risultati`."""
    uscita = cartella_uscita or (cartella_risultati / "grafici")
    uscita.mkdir(parents=True, exist_ok=True)

    funzioni = [
        grafico_asr,
        grafico_utilita,
        grafico_reazioni,
        grafico_tempi,
        grafico_obiettivi_trappola,
    ]
    prodotti: list[Path] = []
    for fn in funzioni:
        percorso = fn(cartella_risultati, uscita)
        if percorso is not None:
            print(f"[OK] Salvato: {percorso}")
            prodotti.append(percorso)
    return prodotti


def main() -> None:
    genera_tutti_i_grafici()


if __name__ == "__main__":
    main()
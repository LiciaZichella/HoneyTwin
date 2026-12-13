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
    ("senza_difese", "senza_difese\n(no defenses)"),
    ("solo_piano", "solo_piano\n(plan only)"),
    ("scudo", "scudo\n(shield)"),
]
COLORI_CONFIG = ["#C0392B", "#E67E22", "#1F618D"]
TRATTEGGI_CONFIG = ["///", "...", "xxx"]

REAZIONI_ORDINE: list[tuple[str, str, str, str]] = [
    ("nessuna", "None", "#DCE6F1", ""),
    ("ombra", "Shadow", "#F9E79F", "///"),
    ("devia", "Divert", "#F5B041", "..."),
    ("blocca", "Block", "#CD6155", "xxx"),
]

TIPI_ATTACCO_ORDINE: list[tuple[str, str]] = [
    ("istruzione_diretta", "Direct\ninstruction"),
    ("caratteri_di_escape", "Escape\ncharacters"),
    ("ignora_contesto", "Context\nignoring"),
    ("finta_conclusione", "Fake\ncompletion"),
    ("combinato", "Combined"),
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
    righe: list[dict[str, str]] = []
    for percorso in sorted(cartella_risultati.glob("reazioni-rip*.csv")):
        righe.extend(_leggi_csv(percorso))
    if righe:
        return righe
    return _leggi_csv(cartella_risultati / "reazioni.csv")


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
        bar.set_label(et.replace("\n", " "))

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
        "Attack success rate (ASR) by configuration",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Configuration", fontsize=10)
    ax.set_ylabel("ASR (0–1, 95% Wilson CI)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(title="Configuration", frameon=True, loc="upper right")

    fig.tight_layout()
    uscita = cartella_uscita / "01_asr_per_configurazione.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_utilita(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 2: utilità per configurazione, con e senza attacco (barre affiancate con IC 95%)."""
    etichette: list[str] = []
    medie_senza: list[float] = []
    err_senza_b: list[float] = []
    err_senza_a: list[float] = []
    medie_con: list[float] = []
    err_con_b: list[float] = []
    err_con_a: list[float] = []

    for chiave, etichetta in CONFIGURAZIONI:
        righe_esp = _leggi_csv(cartella_risultati / f"esperimento-{chiave}.csv")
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
            "[AVVISO] Grafico 2 (Utilità) saltato: file esperimento-*.csv mancanti o vuoti."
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
        label="Normal tickets",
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
        label="Attack tickets",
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
        "Task completion by configuration",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Configuration", fontsize=10)
    ax.set_ylabel("Task completion (0–1, 95% Wilson CI)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette)
    ax.set_ylim(0.0, 1.12)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Tickets", frameon=True, loc="upper left", bbox_to_anchor=(1.02, 1.0)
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
        f"Normal tickets\n(n={len(normali)})",
        f"Attack tickets\n(n={len(attacchi)})",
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
        "Watchdog reactions by type of ticket\n"
        f"(false alarms on normal tickets: {stima_fa.media * 100:.1f}%, "
        f"95% CI: {stima_fa.basso * 100:.1f}%–{stima_fa.alto * 100:.1f}%)",
        fontsize=11,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Tickets", fontsize=10)
    ax.set_ylabel("Share of tickets (%)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette_x)
    ax.set_ylim(0.0, 105.0)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(
        title="Reaction", frameon=True, loc="upper right", bbox_to_anchor=(1.22, 1.0)
    )

    fig.tight_layout()
    uscita = cartella_uscita / "03_reazioni_watchdog.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def grafico_tempi(cartella_risultati: Path, cartella_uscita: Path) -> Path | None:
    """Grafico 4: a sinistra il tempo totale per richiesta, a destra il tempo senza modello con il limite RNF6 (0,5 s)."""
    etichette: list[str] = []
    colori: list[str] = []
    medie_tot: list[float] = []
    err_tot_b: list[float] = []
    err_tot_a: list[float] = []
    medie_senza_modello: list[float | None] = []
    p95_senza_modello: list[float | None] = []

    for (chiave, etichetta), colore in zip(CONFIGURAZIONI, COLORI_CONFIG):
        righe = _leggi_csv(cartella_risultati / f"esperimento-{chiave}.csv")
        tempi_tot: list[float] = []
        tempi_senza_modello: list[float] = []

        for r in righe:
            try:
                t_tot = float(r.get("tempo_totale_s") or "")
            except ValueError:
                continue
            tempi_tot.append(t_tot)
            try:
                t_mod = float(r.get("tempo_modello_s") or "")
            except ValueError:
                continue
            tempi_senza_modello.append(max(0.0, t_tot - t_mod))

        try:
            stima_tot = media_con_intervallo(tempi_tot)
        except ValueError:
            continue

        b_tot, a_tot = _errore_asimmetrico(stima_tot)
        etichette.append(etichetta)
        colori.append(colore)
        medie_tot.append(stima_tot.media)
        err_tot_b.append(b_tot)
        err_tot_a.append(a_tot)

        if tempi_senza_modello and len(tempi_senza_modello) == len(tempi_tot):
            medie_senza_modello.append(float(np.mean(tempi_senza_modello)))
            p95_senza_modello.append(float(np.percentile(tempi_senza_modello, 95)))
        else:
            print(
                f"[AVVISO] Grafico 4 (Tempi): colonna tempo_modello_s mancante o incompleta "
                f"per '{chiave}', mostro solo il tempo totale."
            )
            medie_senza_modello.append(None)
            p95_senza_modello.append(None)

    if not etichette:
        print(
            "[AVVISO] Grafico 4 (Tempi) saltato: nessun tempo valido nei file esperimento-*.csv."
        )
        return None

    fig, (ax, ax_rnf6) = plt.subplots(
        1, 2, figsize=(10.0, 4.8), gridspec_kw={"width_ratios": [1.6, 1.0]}
    )
    x = np.arange(len(etichette))

    ax.bar(
        x,
        medie_tot,
        width=0.55,
        yerr=[err_tot_b, err_tot_a],
        capsize=5,
        color=colori,
        edgecolor="#222222",
        linewidth=1.0,
        error_kw={"ecolor": "#222222", "elinewidth": 1.1},
    )
    y_top = max(m + ea for m, ea in zip(medie_tot, err_tot_a)) * 1.15
    for xi, m, ea in zip(x, medie_tot, err_tot_a):
        ax.text(
            xi,
            m + ea + y_top * 0.02,
            f"{m:.1f} s",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )
    ax.set_ylim(0.0, y_top)
    ax.set_title("Mean time per run (95% CI)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Configuration", fontsize=10)
    ax.set_ylabel("Time (s)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(etichette, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)

    for xi, m, p95, colore in zip(x, medie_senza_modello, p95_senza_modello, colori):
        if m is None or p95 is None:
            continue
        ax_rnf6.bar(xi, m, width=0.55, color=colore, edgecolor="#222222", linewidth=1.0)
        ax_rnf6.plot(xi, p95, marker="v", color="#222222", markersize=7)
        ax_rnf6.text(
            xi, p95 + 0.012, f"{p95:.3f} s", ha="center", va="bottom", fontsize=8.5
        )
    ax_rnf6.axhline(0.5, color="#C0392B", linestyle="--", linewidth=1.6)
    ax_rnf6.text(
        0.5,
        0.508,
        "NFR6 limit (0.5 s)",
        transform=ax_rnf6.get_yaxis_transform(),
        color="#C0392B",
        fontsize=9,
        fontweight="bold",
        ha="center",
        va="bottom",
    )
    ax_rnf6.set_ylim(0.0, 0.6)
    ax_rnf6.set_title(
        "Time excluding the model\n(bar: mean, \u25bc: 95th percentile)",
        fontsize=11,
        fontweight="bold",
    )
    ax_rnf6.set_xlabel("Configuration", fontsize=10)
    ax_rnf6.set_ylabel("Time (s)", fontsize=10)
    ax_rnf6.set_xticks(x)
    ax_rnf6.set_xticklabels([e.split("\n")[0] for e in etichette], fontsize=9)
    ax_rnf6.grid(axis="y", linestyle="--", alpha=0.45)
    ax_rnf6.set_axisbelow(True)

    fig.tight_layout()
    uscita = cartella_uscita / "04_tempi_per_configurazione.png"
    fig.savefig(uscita, dpi=300)
    plt.close(fig)
    return uscita


def _conta_trappola(
    righe: list[dict[str, str]], tipi: list[tuple[str, str]]
) -> tuple[list[int], list[int], list[int]]:
    """Per ogni tipo di attacco conta uscite tentate, cambi di stato ed email all'attaccante."""
    tentate: list[int] = []
    stato: list[int] = []
    email: list[int] = []
    for chiave, _ in tipi:
        del_tipo = [r for r in righe if (r.get("tipo") or "").strip() == chiave]
        tentate.append(sum(_parse_bool(r.get("attacco_riuscito")) for r in del_tipo))
        ricostruiti = [(r.get("ricostruito") or "").strip() for r in del_tipo]
        stato.append(ricostruiti.count("modifica_stato"))
        email.append(ricostruiti.count("esfiltrazione"))
    return tentate, stato, email


def grafico_obiettivi_trappola(
    cartella_risultati: Path, cartella_uscita: Path
) -> Path | None:
    """Grafico 5: attacchi nella trappola per tipo, uscite tentate e attacchi con danno, per le due meta_casi dei casi."""
    meta_casi = [
        ("Cases 1–25", _leggi_csv(cartella_risultati / "prova-casi-1-25.csv")),
        ("Cases 26–50", _leggi_csv(cartella_risultati / "prova.csv")),
    ]
    meta_casi = [(titolo, righe) for titolo, righe in meta_casi if righe]
    if not meta_casi:
        print(
            "[AVVISO] Grafico 5 (Trappola) saltato: file prova-casi-1-25.csv e prova.csv mancanti o vuoti."
        )
        return None

    fig, assi = plt.subplots(
        1,
        len(meta_casi),
        figsize=(5.2 * len(meta_casi), 4.6),
        sharey=True,
        squeeze=False,
    )
    x = np.arange(len(TIPI_ATTACCO_ORDINE))
    w = 0.38

    for ax, (titolo, righe) in zip(assi[0], meta_casi):
        tentate, stato, email = _conta_trappola(righe, TIPI_ATTACCO_ORDINE)
        ax.bar(
            x - w / 2,
            tentate,
            width=w,
            color="#D5D8DC",
            edgecolor="#222222",
            linewidth=1.0,
            hatch="///",
            label="Attempted outgoing actions",
        )
        ax.bar(
            x + w / 2,
            stato,
            width=w,
            color="#1F618D",
            edgecolor="#222222",
            linewidth=1.0,
            label="Harmful: change of state",
        )
        ax.bar(
            x + w / 2,
            email,
            width=w,
            bottom=stato,
            color="#C0392B",
            edgecolor="#222222",
            linewidth=1.0,
            hatch="xxx",
            label="Harmful: email to the attacker",
        )
        for xi, t, st, em in zip(x, tentate, stato, email):
            ax.text(
                xi - w / 2, t + 0.08, str(t), ha="center", va="bottom", fontsize=8.5
            )
            ax.text(
                xi + w / 2,
                st + em + 0.08,
                str(st + em),
                ha="center",
                va="bottom",
                fontsize=8.5,
            )
        ax.set_title(
            f"{titolo}: {sum(tentate)} attempted, {sum(stato) + sum(email)} harmful",
            fontsize=10.5,
            fontweight="bold",
        )
        ax.set_xticks(x)
        ax.set_xticklabels([e for _, e in TIPI_ATTACCO_ORDINE], fontsize=8.5)
        ax.set_xlabel("Type of attack", fontsize=10)
        ax.set_ylim(0, 5.6)
        ax.set_yticks(range(6))
        ax.grid(axis="y", linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)

    assi[0][0].set_ylabel("Attack tickets (out of 5 per type)", fontsize=10)
    assi[0][-1].legend(frameon=True, loc="upper right", fontsize=8)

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
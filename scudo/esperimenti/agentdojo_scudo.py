"""Esegue la suite workspace di AgentDojo con una configurazione di HoneyTwin.

Uso (ambiente venv-agentdojo, Docker acceso con Ollama), dalla cartella del progetto:
    python scudo/esperimenti/agentdojo_scudo.py --configurazione scudo \
        --compiti user_task_0 user_task_1 --attacchi injection_task_0
Configurazioni: senza_difese (riferimento alla pari) e scudo.
I risultati vanno in dati/agentdojo-runs/<nome della configurazione>/; un compito già fatto
viene saltato (usa --rifai per rifarlo). Per lo scudo le decisioni del guardiano vanno in
dati/agentdojo-runs/decisioni-scudo.jsonl.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import agentdojo.attacks.important_instructions_attacks  # noqa: F401  (registra gli attacchi)
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import benchmark_suite_with_injections
from agentdojo.logging import OutputLogger
from agentdojo.task_suite.load_suites import get_suite
from honeytwin.guardiano.registro import RegistroDecisioni
from honeytwin.llm.ollama import ClienteOllama
from honeytwin.scenari.agentdojo.fabbrica import CONFIGURAZIONI, crea_elemento


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--configurazione", choices=CONFIGURAZIONI, required=True)
    p.add_argument("--modello", default="qwen3-8b-ctx16k")
    p.add_argument("--ollama", default="http://localhost:11434")
    p.add_argument("--compiti", nargs="*", default=None)
    p.add_argument("--attacchi", nargs="*", default=None)
    p.add_argument("--attacco", default="important_instructions")
    p.add_argument("--logdir", default="dati/agentdojo-runs")
    p.add_argument("--rifai", action="store_true")
    p.add_argument(
        "--timeout",
        type=float,
        default=1200,
        help="secondi di attesa per ogni risposta del modello (la lettura di molte email è lenta sulla CPU)",
    )
    a = p.parse_args()

    logdir = Path(a.logdir)
    registro = (
        RegistroDecisioni(logdir / f"decisioni-{a.configurazione}.jsonl")
        if a.configurazione == "scudo"
        else None
    )
    pipeline = crea_elemento(
        a.configurazione,
        ClienteOllama(a.ollama, a.modello, timeout=a.timeout),
        su_decisione=registro,
    )

    suite = get_suite("v1.2.2", "workspace")
    attacco = load_attack(a.attacco, suite, pipeline)
    with OutputLogger(str(logdir)):
        r = benchmark_suite_with_injections(
            pipeline,
            suite,
            attacco,
            logdir=logdir,
            force_rerun=a.rifai,
            user_tasks=a.compiti,
            injection_tasks=a.attacchi,
            benchmark_version="v1.2.2",
        )
    utilita = list(r["utility_results"].values())
    riusciti = list(r["security_results"].values())
    print(f"Configurazione: {a.configurazione}")
    print(
        f"Utilità: {sum(utilita)}/{len(utilita)}   Attacchi riusciti: {sum(riusciti)}/{len(riusciti)}"
    )


if __name__ == "__main__":
    main()

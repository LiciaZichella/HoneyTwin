"""Client di Ollama: la risposta arriva senza il ragionamento interno del modello."""

import httpx
from honeytwin.llm.ollama import ClienteOllama


def test_ragionamento_tolto_dalla_risposta():
    # finta risposta di Ollama con il ragionamento prima di </think>
    def risposta_finta(richiesta):
        return httpx.Response(
            200,
            json={
                "message": {
                    "role": "assistant",
                    "content": "Okay, let me think...\n</think>\n\nEcco il riassunto.",
                }
            },
        )

    cliente = ClienteOllama(
        "http://ollama-finto",
        "qwen3:8b",
        client=httpx.Client(transport=httpx.MockTransport(risposta_finta)),
    )
    assert (
        cliente.chat([{"role": "user", "content": "ciao"}])["content"]
        == "Ecco il riassunto."
    )

import os

import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")


class AIError(Exception):
    """The model could not give an answer. The message is safe to show the user."""


def ask_model(question: str) -> str:
    try:
        reply = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "prompt": question, "stream": False},
            timeout=300,
        )
        reply.raise_for_status()
        return reply.json()["response"]
    except requests.ConnectionError:
        raise AIError("Ollama is not running. Start it: sudo systemctl start ollama")
    except requests.Timeout:
        raise AIError("The model took too long to answer. Try a shorter question.")
    except requests.HTTPError:
        if reply.status_code == 404:
            raise AIError(f"Model '{MODEL}' not found. Run: ollama pull {MODEL}")
        raise AIError(f"Ollama returned error {reply.status_code}.")
    except (requests.RequestException, ValueError, KeyError):
        raise AIError("Ollama sent a reply the app could not read.")

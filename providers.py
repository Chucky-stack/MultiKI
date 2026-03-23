"""
Multi-KI Agent - Provider-Konfiguration
Alle Anbieter nutzen OpenAI-kompatible APIs
"""

import os
from openai import OpenAI

# Alle verfuegbaren KI-Anbieter
PROVIDERS = {
    "gemini": {
        "name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.0-flash",
        "env_key": "GEMINI_API_KEY",
        "info": "1500 Req/Tag, 1M Context",
    },
    "groq": {
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "env_key": "GROQ_API_KEY",
        "info": "14.400 Req/Tag, schnellste Antworten",
    },
    "cerebras": {
        "name": "Cerebras",
        "base_url": "https://api.cerebras.ai/v1",
        "model": "qwen-3-235b-a22b-instruct-2507",
        "env_key": "CEREBRAS_API_KEY",
        "info": "1M Tokens/Tag, Qwen3 235B",
    },
    "mistral": {
        "name": "Mistral",
        "base_url": "https://api.mistral.ai/v1",
        "model": "mistral-small-latest",
        "env_key": "MISTRAL_API_KEY",
        "info": "1 Mrd Tokens/Monat",
    },
    "openrouter": {
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.3-70b-instruct:free",
        "env_key": "OPENROUTER_API_KEY",
        "info": "27+ freie Modelle",
    },
    "github": {
        "name": "GitHub Models",
        "base_url": "https://models.inference.ai.azure.com",
        "model": "gpt-4o-mini",
        "env_key": "GITHUB_TOKEN",
        "info": "GPT-4o-mini ueber GitHub PAT",
    },
    "ollama": {
        "name": "Ollama (lokal)",
        "base_url": "http://localhost:11434/v1",
        "model": "llama3.2",
        "env_key": None,
        "info": "Unbegrenzt, laeuft lokal",
    },
}


def get_available_providers():
    """Gibt alle Provider zurueck die einen API-Key haben (oder keinen brauchen)"""
    available = {}
    for key, config in PROVIDERS.items():
        env_key = config["env_key"]
        if env_key is None:
            # Ollama braucht keinen Key
            available[key] = config
        elif os.getenv(env_key):
            available[key] = config
    return available


def create_client(provider_key):
    """Erstellt einen OpenAI-Client fuer den gewaehlten Provider"""
    config = PROVIDERS[provider_key]
    env_key = config["env_key"]

    # API-Key holen (Ollama braucht keinen echten)
    api_key = os.getenv(env_key) if env_key else "ollama"

    client = OpenAI(
        api_key=api_key,
        base_url=config["base_url"],
    )
    return client


def send_message(provider_key, messages, stream=True):
    """Sendet eine Nachricht an den Provider und gibt die Antwort zurueck"""
    config = PROVIDERS[provider_key]
    client = create_client(provider_key)

    try:
        if stream:
            # Streaming-Antwort fuer Live-Ausgabe
            response = client.chat.completions.create(
                model=config["model"],
                messages=messages,
                stream=True,
            )
            return response
        else:
            # Komplette Antwort auf einmal
            response = client.chat.completions.create(
                model=config["model"],
                messages=messages,
                stream=False,
            )
            return response.choices[0].message.content
    except Exception as e:
        raise ConnectionError(f"{config['name']} Fehler: {e}")


def send_to_multiple(provider_keys, messages):
    """Sendet dieselbe Nachricht an mehrere Provider (Vergleichsmodus)"""
    results = {}
    for key in provider_keys:
        try:
            answer = send_message(key, messages, stream=False)
            results[key] = {"success": True, "answer": answer}
        except Exception as e:
            results[key] = {"success": False, "error": str(e)}
    return results

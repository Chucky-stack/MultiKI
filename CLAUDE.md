# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projekt

Multi-KI Agent — Python-Terminal-Tool das mehrere kostenlose KI-APIs unter einer Oberfläche vereint. Alle Provider nutzen OpenAI-kompatible Endpoints über die `openai`-Library.

## Starten & Entwickeln

```bash
pip install -r requirements.txt
python main.py
```

API-Keys in `.env` eintragen (Vorlage: `.env.example`). Mindestens ein Key nötig zum Starten.

## Architektur

Zwei Dateien, klare Trennung:

- **`providers.py`** — Provider-Registry (`PROVIDERS` dict), Client-Erstellung, Message-Sending. Jeder Provider ist ein dict mit `name`, `base_url`, `model`, `env_key`, `info`. Alle nutzen `openai.OpenAI()` mit unterschiedlicher `base_url`.
- **`main.py`** — Terminal-UI mit `rich`. Hauptschleife verarbeitet Slash-Befehle (`/ki`, `/vergleich`, `/diskussion`, etc.) und leitet an Provider weiter. Chat-Verlauf wird pro Provider in `chat_histories` dict gehalten.

Neuen Provider hinzufügen: Eintrag in `PROVIDERS` dict in `providers.py` + Key-Variable in `.env.example`.

## Modi

- **Chat**: Streaming-Antwort vom aktuellen Provider
- **Vergleich**: Gleiche Frage an alle verfügbaren Provider (non-streaming)
- **Diskussion**: KIs diskutieren automatisch miteinander — Provider werden vorher auf Erreichbarkeit getestet, nicht erreichbare werden übersprungen

## Bekannte Einschränkungen

- Gemini Free Tier zeigt oft `quota: 0` bei neuen Keys — kann Stunden dauern bis aktiv
- OpenRouter freie Modelle haben upstream Rate-Limits (429)
- Windows braucht UTF-8 Encoding-Fix (bereits in main.py implementiert)
- Modellnamen ändern sich bei Providern — bei 404-Fehlern via `client.models.list()` aktuelle Modelle abrufen

## Code-Standards

- Kommentare und UI-Texte: Deutsch
- Variablen/Funktionsnamen: Englisch
- Keine Umlaute in Code-Strings (verwende `ue`, `ae`, `oe` statt `ü`, `ä`, `ö`)

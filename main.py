"""
Multi-KI Agent - Hauptprogramm
Ein Tool, viele KIs: Gemini, Groq, Cerebras, Mistral, OpenRouter, GitHub Models, Ollama
"""

import sys
import os

# Windows-Encoding auf UTF-8 setzen
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich.live import Live
from rich.text import Text

from providers import (
    PROVIDERS,
    get_available_providers,
    send_message,
    send_to_multiple,
)

# .env laden
load_dotenv()

console = Console()

# Chat-Verlauf pro Provider
chat_histories = {}
# Aktuell gewaehlter Provider
current_provider = None


def show_welcome():
    """Willkommensnachricht anzeigen"""
    console.print(
        Panel(
            "[bold cyan]Multi-KI Agent[/bold cyan]\n"
            "Ein Tool, viele KIs - alle kostenlos",
            border_style="cyan",
        )
    )


def show_providers():
    """Zeigt alle Provider und ihren Status"""
    table = Table(title="Verfuegbare KIs", border_style="cyan")
    table.add_column("#", style="dim", width=3)
    table.add_column("Provider", style="bold")
    table.add_column("Modell", style="dim")
    table.add_column("Info")
    table.add_column("Status", justify="center")

    available = get_available_providers()

    for i, (key, config) in enumerate(PROVIDERS.items(), 1):
        if key in available:
            status = "[green]bereit[/green]"
        else:
            status = "[red]kein Key[/red]"
        table.add_row(
            str(i),
            config["name"],
            config["model"],
            config["info"],
            status,
        )

    console.print(table)
    console.print()


def show_help():
    """Hilfemenue anzeigen"""
    help_text = """
[bold cyan]Befehle:[/bold cyan]

  [bold]/ki [Name][/bold]        Provider wechseln (z.B. /ki gemini)
  [bold]/ki [Nr][/bold]          Provider per Nummer waehlen (z.B. /ki 1)
  [bold]/liste[/bold]            Alle Provider anzeigen
  [bold]/vergleich[/bold]        Frage an ALLE verfuegbaren KIs senden
  [bold]/diskussion [Thema][/bold] KIs diskutieren automatisch miteinander
  [bold]/neu[/bold]              Chat-Verlauf loeschen
  [bold]/keys[/bold]             API-Key Einrichtung anzeigen
  [bold]/hilfe[/bold]            Diese Hilfe anzeigen
  [bold]/quit[/bold]             Beenden

[bold cyan]Einfach lostippen = Frage an die aktuelle KI senden[/bold cyan]
"""
    console.print(Panel(help_text, title="Hilfe", border_style="cyan"))


def show_key_setup():
    """Zeigt Anleitung zum Einrichten der API-Keys"""
    setup_text = """
[bold cyan]API-Keys einrichten[/bold cyan]

Oeffne die [bold].env[/bold] Datei im MultiKI-Ordner und trage deine Keys ein.
Alle Anbieter sind kostenlos und brauchen keine Kreditkarte:

1. [bold]Gemini[/bold]     → https://aistudio.google.com/apikey
2. [bold]Groq[/bold]       → https://console.groq.com/keys
3. [bold]Cerebras[/bold]   → https://cloud.cerebras.ai/
4. [bold]Mistral[/bold]    → https://console.mistral.ai/api-keys
5. [bold]OpenRouter[/bold] → https://openrouter.ai/keys
6. [bold]GitHub[/bold]     → https://github.com/settings/tokens

Danach MultiKI neu starten.
"""
    console.print(Panel(setup_text, border_style="yellow"))


def select_provider(choice):
    """Provider per Name oder Nummer waehlen"""
    global current_provider

    # Per Nummer
    if choice.isdigit():
        idx = int(choice) - 1
        keys = list(PROVIDERS.keys())
        if 0 <= idx < len(keys):
            provider_key = keys[idx]
        else:
            console.print("[red]Ungueltige Nummer.[/red]")
            return
    else:
        # Per Name
        provider_key = choice.lower().strip()

    if provider_key not in PROVIDERS:
        console.print(f"[red]Provider '{provider_key}' nicht gefunden.[/red]")
        return

    available = get_available_providers()
    if provider_key not in available:
        env_key = PROVIDERS[provider_key]["env_key"]
        console.print(
            f"[red]{PROVIDERS[provider_key]['name']} hat keinen API-Key.[/red]"
        )
        console.print(f"[dim]Setze {env_key} in der .env Datei.[/dim]")
        return

    current_provider = provider_key
    name = PROVIDERS[provider_key]["name"]
    model = PROVIDERS[provider_key]["model"]
    console.print(f"[green]Gewechselt zu {name} ({model})[/green]")


def auto_select_provider():
    """Waehlt automatisch den ersten verfuegbaren Provider"""
    global current_provider
    available = get_available_providers()

    # Bevorzugte Reihenfolge
    preferred = ["gemini", "groq", "cerebras", "mistral", "openrouter", "github", "ollama"]
    for key in preferred:
        if key in available:
            current_provider = key
            return True

    return False


def get_chat_history(provider_key):
    """Gibt den Chat-Verlauf fuer einen Provider zurueck"""
    if provider_key not in chat_histories:
        chat_histories[provider_key] = []
    return chat_histories[provider_key]


def chat(user_input):
    """Sendet eine Nachricht an den aktuellen Provider"""
    if not current_provider:
        console.print("[red]Kein Provider ausgewaehlt! Nutze /ki [Name][/red]")
        return

    history = get_chat_history(current_provider)
    history.append({"role": "user", "content": user_input})

    provider_name = PROVIDERS[current_provider]["name"]
    console.print(f"\n[bold cyan]{provider_name}:[/bold cyan]")

    try:
        # Streaming-Antwort
        stream = send_message(current_provider, history, stream=True)
        full_response = ""

        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                text = chunk.choices[0].delta.content
                full_response += text
                console.print(text, end="")

        console.print()  # Neue Zeile am Ende

        # Antwort im Verlauf speichern
        history.append({"role": "assistant", "content": full_response})

    except Exception as e:
        console.print(f"\n[red]Fehler: {e}[/red]")
        # Letzte User-Nachricht entfernen bei Fehler
        history.pop()

        # Fallback versuchen
        available = get_available_providers()
        others = [k for k in available if k != current_provider]
        if others:
            console.print(
                f"[yellow]Tipp: Wechsle mit /ki {others[0]} zu einem anderen Provider.[/yellow]"
            )


def discussion_mode(topic, rounds=3):
    """KIs diskutieren automatisch miteinander ueber ein Thema"""
    available = get_available_providers()

    # Provider vorher testen — nur die nehmen, die wirklich antworten
    participants = []
    for k in available:
        if k == "ollama":
            continue
        try:
            test_msg = [{"role": "user", "content": "Sage nur: ok"}]
            send_message(k, test_msg, stream=False)
            participants.append(k)
            console.print(f"  [green]{PROVIDERS[k]['name']}... bereit[/green]")
        except Exception:
            console.print(f"  [red]{PROVIDERS[k]['name']}... nicht erreichbar, uebersprungen[/red]")

    if len(participants) < 2:
        console.print("[red]Mindestens 2 Provider noetig fuer eine Diskussion.[/red]")
        return

    console.print(Panel(
        f"[bold cyan]Diskussion: {topic}[/bold cyan]\n"
        f"Teilnehmer: {', '.join(PROVIDERS[p]['name'] for p in participants)}\n"
        f"Runden: {rounds}\n"
        f"[dim]Strg+C zum Abbrechen[/dim]",
        border_style="cyan",
    ))

    # Gesamter Diskussionsverlauf
    discussion_log = []

    for round_num in range(1, rounds + 1):
        console.print(f"\n[bold yellow]--- Runde {round_num} von {rounds} ---[/bold yellow]\n")

        for provider_key in participants:
            name = PROVIDERS[provider_key]["name"]

            # System-Prompt fuer die Diskussion
            system_msg = (
                f"Du bist {name} und nimmst an einer KI-Diskussion teil. "
                f"Das Thema ist: \"{topic}\". "
                f"Antworte kurz und praegnant (max 3-4 Saetze). "
                f"Beziehe dich auf vorherige Beitraege wenn vorhanden. "
                f"Bringe eine eigene Perspektive ein, wiederhole nicht einfach."
            )

            # Bisherigen Verlauf als Kontext mitgeben
            if discussion_log:
                context = "\n\n".join(
                    f"{entry['name']}: {entry['text']}" for entry in discussion_log
                )
                user_msg = f"Bisherige Diskussion:\n\n{context}\n\nDein Beitrag:"
            else:
                user_msg = f"Starte die Diskussion zum Thema: {topic}"

            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ]

            console.print(f"[bold green]{name}:[/bold green]")

            try:
                # Streaming-Antwort
                stream = send_message(provider_key, messages, stream=True)
                full_response = ""

                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        text = chunk.choices[0].delta.content
                        full_response += text
                        console.print(text, end="")

                console.print("\n")

                discussion_log.append({"name": name, "provider": provider_key, "text": full_response})

            except Exception as e:
                console.print(f"[red]  Fehler: {e}[/red]\n")

    # Zusammenfassung am Ende
    console.print("[bold yellow]--- Zusammenfassung ---[/bold yellow]\n")

    # Provider fuer Zusammenfassung: den nehmen der am wenigsten genutzt wurde
    summary_provider = participants[-1]
    summary_name = PROVIDERS[summary_provider]["name"]
    context = "\n\n".join(f"{entry['name']}: {entry['text']}" for entry in discussion_log)

    summary_messages = [
        {"role": "system", "content": "Fasse die folgende KI-Diskussion neutral und kurz zusammen. Was waren die Hauptpunkte? Wo waren sich die KIs einig, wo nicht?"},
        {"role": "user", "content": f"Thema: {topic}\n\n{context}"},
    ]

    console.print(f"[dim]Zusammenfassung von {summary_name}:[/dim]")

    try:
        stream = send_message(summary_provider, summary_messages, stream=True)
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                console.print(chunk.choices[0].delta.content, end="")
        console.print("\n")
    except Exception as e:
        console.print(f"[red]Zusammenfassung fehlgeschlagen: {e}[/red]")


def compare_mode(user_input):
    """Sendet die Frage an alle verfuegbaren Provider"""
    available = get_available_providers()

    if len(available) == 0:
        console.print("[red]Keine Provider verfuegbar. Richte erst API-Keys ein (/keys)[/red]")
        return

    console.print(f"\n[bold cyan]Vergleichsmodus - Frage an {len(available)} KIs...[/bold cyan]\n")

    messages = [{"role": "user", "content": user_input}]
    results = send_to_multiple(list(available.keys()), messages)

    for key, result in results.items():
        name = PROVIDERS[key]["name"]
        if result["success"]:
            console.print(Panel(
                Markdown(result["answer"]),
                title=f"[bold]{name}[/bold]",
                border_style="green",
            ))
        else:
            console.print(Panel(
                f"[red]{result['error']}[/red]",
                title=f"[bold]{name}[/bold]",
                border_style="red",
            ))
        console.print()


def main():
    """Hauptschleife"""
    show_welcome()
    show_providers()

    # Automatisch ersten verfuegbaren Provider waehlen
    if auto_select_provider():
        name = PROVIDERS[current_provider]["name"]
        console.print(f"[green]Aktiver Provider: {name}[/green]")
    else:
        console.print("[yellow]Keine Provider verfuegbar! Richte API-Keys ein (/keys)[/yellow]")

    console.print("[dim]Tippe /hilfe fuer Befehle[/dim]\n")

    # Vergleichsmodus-Flag
    compare_next = False

    while True:
        try:
            # Prompt mit aktuellem Provider
            provider_label = PROVIDERS[current_provider]["name"] if current_provider else "---"
            user_input = console.input(f"[bold cyan]{provider_label}>[/bold cyan] ").strip()

            if not user_input:
                continue

            # Befehle verarbeiten
            lower_input = user_input.lower()

            if lower_input in ("/quit", "/q", "/exit"):
                console.print("[dim]Tschuess![/dim]")
                break

            elif lower_input == "/hilfe" or lower_input == "/help":
                show_help()

            elif lower_input == "/liste" or lower_input == "/list":
                show_providers()

            elif lower_input == "/keys":
                show_key_setup()

            elif lower_input == "/neu" or lower_input == "/new":
                chat_histories.clear()
                console.print("[green]Chat-Verlauf geloescht.[/green]")

            elif lower_input.startswith("/ki "):
                choice = user_input[4:].strip()
                select_provider(choice)

            elif lower_input == "/vergleich" or lower_input == "/compare":
                compare_next = True
                console.print("[cyan]Vergleichsmodus aktiv. Naechste Frage geht an alle KIs.[/cyan]")

            elif lower_input.startswith("/diskussion ") or lower_input.startswith("/discuss "):
                topic = user_input.split(" ", 1)[1].strip()
                if topic:
                    discussion_mode(topic)
                else:
                    console.print("[red]Bitte Thema angeben: /diskussion [Thema][/red]")

            elif lower_input.startswith("/"):
                console.print(f"[red]Unbekannter Befehl: {user_input}[/red]")
                console.print("[dim]Tippe /hilfe fuer alle Befehle[/dim]")

            else:
                # Normale Frage oder Vergleichsmodus
                if compare_next:
                    compare_next = False
                    compare_mode(user_input)
                else:
                    chat(user_input)

        except KeyboardInterrupt:
            console.print("\n[dim]Tschuess![/dim]")
            break
        except EOFError:
            break


if __name__ == "__main__":
    main()

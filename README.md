# beyonder-grafik-skill

Claude-Code-Skill zur Generierung von BEYONDER-Hero-Bildern im Glassmorphism-Stil
via Gemini 3 Pro Image Preview. Portierte Variante des `/grafik`-Befehls aus
dem BEYONDER OS Telegram-Bot.

## Installation

### Als Claude-Code-Skill (empfohlen)

```bash
# In Claude Code:
/plugin install BEYONDERnow/beyonder-grafik-skill
```

Oder manuell:

```bash
git clone git@github.com:BEYONDERnow/beyonder-grafik-skill.git \
  ~/.claude/skills/beyonder-grafik
```

### Direkt als CLI

```bash
git clone git@github.com:BEYONDERnow/beyonder-grafik-skill.git
cd beyonder-grafik-skill
pip install -r requirements.txt
```

## Voraussetzungen

- Python 3.10+
- Pillow (`Pillow>=10`)
- API-Keys:
  - `GOOGLE_API_KEY` (Gemini 3 Pro Image Preview)
  - `ANTHROPIC_API_KEY` (Claude Sonnet fuer Prompt-Bau, Claude Haiku fuer Hook)
- Fuer Branded-Modus: BEYONDER Corporate Design Assets (Logo + Gilroy/Montserrat-Fonts)
  unter `~/Library/CloudStorage/GoogleDrive-chris@beyonder.ch/Meine Ablage/Marketing/Corporate Design/`

## Verwendung

### Aus Claude Code

```
Erstelle mir ein BEYONDER-Hero-Bild zum Thema "KI im Mittelstand"
```

Claude Code findet den Skill ueber das Trigger-Wort `bild`/`grafik`/`hero-image` und
ruft `scripts/generate.py` mit den passenden Parametern auf.

### Direkt per CLI

```bash
# Schnellstes Bild
python scripts/generate.py --motif "Ein futuristisches KI-Dashboard" --mode quick

# Drei Branded-Varianten mit Auto-Hook
python scripts/generate.py --motif "KI im Mittelstand" \
  --auto-hook --source "BEYONDER" --mode branded --out ./out
```

### Parameter

| Flag | Pflicht | Default | Beschreibung |
|------|---------|---------|--------------|
| `--motif` | ja | — | Motiv-Beschreibung (kurz und konkret) |
| `--hook` | nein | — | Hook-Text fuer Branding-Overlay (max 8 Woerter) |
| `--source` | nein | `""` | Source-Chip-Text (z.B. `BEYONDER`) |
| `--mode` | nein | `quick` | `quick`, `branded` oder `all` |
| `--out` | nein | `./out` | Output-Verzeichnis |
| `--auto-hook` | nein | off | Hook via Claude Haiku generieren wenn nicht angegeben |
| `--verbose` | nein | off | Debug-Logs |

## Modi

- **quick** — Ein 16:9 Roh-Bild via Gemini, keine Nachbearbeitung
- **branded** — Drei Branded-Varianten (16:9, 9:16, 4:5) mit Hook, Source-Chip, Logo
- **all** — Branded + drei saubere Crops ohne Branding

## Secrets

Reihenfolge der Schluesselsuche:

1. Process-Environment (`GOOGLE_API_KEY`, `ANTHROPIC_API_KEY`)
2. BEYONDER-Env-Datei via `bey get tokens.telegram.beyonderos_bot.env_file`
3. Fallback: `~/Developer/BEYONDERnow/ai-dispatcher/.env`

Siehe `~/.beyonder-dispatcher/README.md` fuer den `bey`-Dispatcher.

## Lizenz

Internal use only — BEYONDER AG, Chris Beyeler.

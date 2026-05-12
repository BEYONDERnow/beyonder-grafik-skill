---
name: beyonder-grafik
description: BEYONDER-Hero-Bilder im Glassmorphism-Stil via Gemini 3 Pro Image Preview erzeugen. Optional Branded-Varianten in 16:9, 9:16, 4:5 mit Hook, Source-Chip und Logo. Verwende diesen Skill wenn der User ein Bild, eine Grafik, ein Hero-Image, ein Social-Image oder ein Banner im BEYONDER-Stil moechte. Trigger-Worte: grafik, bild erstellen, bild generieren, hero-image, beyonder-bild, banner.
---

# BEYONDER Grafik

Dieser Skill erzeugt Hero-Bilder im BEYONDER-Glassmorphism-Stil. Er ist die Claude-Code-Version des `/grafik`-Befehls aus dem BEYONDER OS Telegram-Bot.

## Wann diesen Skill nutzen

- Der User moechte ein Hero-Image, Bild, Grafik, Banner oder Social-Image im BEYONDER-Stil
- Der User braucht ein Bild fuer LinkedIn, Notion, Newsletter oder Website
- Der User gibt ein Motiv vor und will eine professionelle Umsetzung im Brand-Stil

## Wann NICHT nutzen

- Der User braucht ein generisches Bild ohne BEYONDER-Branding -> nutze allgemeines Image-Tool
- Der User braucht eine Mockup-Skizze -> nutze `frontend-design` oder `superdesign`

## Workflow

1. Frage den User nach dem **Motiv** (knapp und konkret). Beispiel: "Ein futuristisches KI-Dashboard mit schwebenden Datenflows".
2. Optional: frage nach **Hook** (max 8 Woerter, erscheint als Headline) und **Source** (kleiner Chip, oft "BEYONDER" oder Themenbereich).
3. Frage nach dem **Modus**:
   - `quick` — nur ein 16:9 Roh-Bild (schnellster Weg)
   - `branded` — 3 Branded-Varianten (16:9, 9:16, 4:5) mit Hook, Source-Chip, Logo
   - `all` — Branded + 3 saubere Crops ohne Branding
4. Fuehre den Skill aus:

```bash
python scripts/generate.py \
  --motif "<MOTIV>" \
  --hook "<OPTIONAL>" \
  --source "<OPTIONAL>" \
  --mode quick \
  --out ./out
```

Beispiele:

```bash
# Schnellstes Bild (16:9 Roh)
python scripts/generate.py --motif "Ein futuristisches KI-Dashboard" --mode quick

# Alle drei Branded-Varianten mit Auto-Hook
python scripts/generate.py --motif "KI im Mittelstand" \
  --auto-hook --source "BEYONDER" --mode branded

# Alles (branded + clean) in eigenen Ordner
python scripts/generate.py --motif "Swiss AI Excellence" --hook "KI fuer die Schweiz" \
  --source "BEYONDER" --mode all --out ./bilder
```

5. Zeige dem User die generierten Dateien (Pfade aus stdout). Bei `branded`/`all` immer beide Varianten erwaehnen, damit er waehlen kann.
6. Bei Feedback ("zu dunkel", "abstrakter") erweitere `--motif` mit dem Hinweis und generiere neu.

## Secrets

Der Skill liest `GOOGLE_API_KEY` und `ANTHROPIC_API_KEY` automatisch in dieser Reihenfolge:

1. Process-Environment
2. BEYONDER-Env-Datei (Default: `~/Developer/BEYONDERnow/ai-dispatcher/.env`, via `bey get tokens.telegram.beyonderos_bot.env_file`)

Wenn beide Quellen leer sind, bricht der Skill mit klarer Fehlermeldung ab.

## Branding-Voraussetzung

Branded-Modus benoetigt die BEYONDER Corporate Design Assets unter
`~/Library/CloudStorage/GoogleDrive-chris@beyonder.ch/Meine Ablage/Marketing/Corporate Design/`
(Logo + Gilroy/Montserrat-Fonts). Quick-Mode funktioniert ohne diese Assets.

## Fallbacks und Fehlerbehandlung

- `429 Rate Limit` -> Skill wartet automatisch 15/30/45/60 Sekunden und probiert bis zu vier Mal
- Fehlende Fonts -> Branding faellt zurueck auf Roh-Bild, Skill warnt im Log
- Kein Bild in Gemini-Response -> klare Fehlermeldung mit Response-Auszug

## Stil-Erinnerung

BEYONDER-Bilder folgen einem strikten Stil: Glassmorphism, Teal-zu-Midnight-Gradient,
Orange/Gold-Akzente, ein klar erkennbares Hauptmotiv. KEIN Text im Bild, keine
verstreuten Floating-Objekte, keine Volumetric-Light-Rays.

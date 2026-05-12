#!/usr/bin/env python3
"""
BEYONDER Grafik Skill — CLI

Erzeugt BEYONDER-Hero-Bilder via Gemini 3 Pro Image Preview im
Glassmorphism-Stil. Optional Branding-Varianten (16:9 / 9:16 / 4:5) mit
Hook, Source-Chip und Logo.

Aufruf:
    python generate.py --motif "Ein futuristisches KI-Dashboard"
    python generate.py --motif "..." --hook "Headline" --source "BEYONDER" \\
                       --mode branded --out ./out

Secrets:
    Liest GOOGLE_API_KEY + ANTHROPIC_API_KEY aus (Reihenfolge):
      1. Process-Environment
      2. Datei, auf die `bey get tokens.telegram.beyonderos_bot.env_file`
         zeigt (zentrale BEYONDER-Konfiguration, Default).
      3. ~/Developer/BEYONDERnow/ai-dispatcher/.env als Fallback.
"""
from __future__ import annotations

import argparse
import base64
import json
import logging
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# image_processor liegt im selben scripts/-Verzeichnis
sys.path.insert(0, str(Path(__file__).resolve().parent))

logger = logging.getLogger("beyonder-grafik")


# ── Secrets-Loader ───────────────────────────────────────────────────────────


def _resolve_env_file() -> Path | None:
    """Ermittelt den BEYONDER-Env-File-Pfad ueber den bey-Dispatcher."""
    candidates: list[Path] = []
    bey = _which("bey")
    if bey:
        try:
            out = subprocess.check_output(
                [bey, "get", "tokens.telegram.beyonderos_bot.env_file"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
            ).strip()
            if out and not out.lower().startswith("bey:"):
                candidates.append(Path(os.path.expanduser(out)))
        except (subprocess.SubprocessError, OSError):
            pass
    candidates.append(Path.home() / "Developer/BEYONDERnow/ai-dispatcher/.env")
    for path in candidates:
        if path.is_file():
            return path
    return None


def _which(cmd: str) -> str | None:
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d) / cmd
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


def _load_dotenv(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("Env-File %s nicht lesbar: %s", path, e)
        return result
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            result[key] = value
    return result


def load_secret(name: str) -> str:
    """Holt einen Secret-Key (env > BEYONDER-Env-File)."""
    if val := os.environ.get(name):
        return val
    env_file = _resolve_env_file()
    if env_file:
        for k, v in _load_dotenv(env_file).items():
            if k == name and v:
                return v
    raise RuntimeError(
        f"Secret {name} nicht gefunden. Setze die Variable im Environment "
        f"oder in der BEYONDER-Env-Datei (siehe README)."
    )


# ── BEYONDER Style Prompt ────────────────────────────────────────────────────

BEYONDER_STYLE = """
BEYONDER Brand Identity — Premium Glassmorphism Hero Image

CORE PRINCIPLE:
- ONE single, instantly recognizable visual subject
- The subject must be a SPECIFIC visual metaphor for THIS exact topic
- NOT a generic icon — a unique, story-telling object or scene

VISUAL STYLE:
- Premium glassmorphism: frosted glass surfaces, translucent layers, subtle refraction
- Apple visionOS / premium tech UI aesthetic
- Isometric or slight 3D perspective
- Clean, sharp, elegant — Swiss precision meets modern tech
- Soft ambient glow from behind glass elements

COLOR PALETTE (BEYONDER BRAND):
- BACKGROUND: Rich teal-to-midnight gradient (#33D099 center -> #101E35 edges)
- WARM ACCENTS: Orange #FF9220 and gold #FCC001 as highlights
- COOL TONES: Aquamarine/teal as dominant atmosphere
- WHITE: Clean white highlights on glass edges

STRICTLY AVOID:
- Volumetric light rays, god rays, fog, smoke, mist
- Dark moody noir atmosphere, pitch black backgrounds
- Low-poly / paper-craft / clay aesthetic
- Photorealistic human faces
- Random text, watermarks, or labels in the image
- Multiple small floating objects scattered around
"""


# ── Anthropic + Gemini API-Calls (stdlib only) ───────────────────────────────


def build_imagen_prompt(motif: str, anthropic_key: str) -> str:
    """Wandelt User-Motiv in einen BEYONDER-Style Imagen-Prompt via Claude Sonnet."""
    body = {
        "model": "claude-sonnet-4-6",
        "max_tokens": 250,
        "messages": [
            {
                "role": "user",
                "content": (
                    f"BRAND STYLE:\n{BEYONDER_STYLE}\n\n"
                    f"USER-MOTIV: {motif}\n\n"
                    "Erstelle einen Imagen-Prompt (max 120 Woerter) der das User-Motiv "
                    "im BEYONDER-Glassmorphism-Stil umsetzt.\n"
                    "REGELN:\n"
                    "- KEIN Text im Bild\n"
                    "- BEYONDER Teal-Gradient Hintergrund\n"
                    "- Premium Glassmorphism Aesthetik\n"
                    "- Spezifisches, einzigartiges Motiv\n\n"
                    "Antworte NUR mit dem Prompt, keine Erklaerungen."
                ),
            }
        ],
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": anthropic_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["content"][0]["text"].strip()


def generate_hook(motif: str, anthropic_key: str) -> str:
    """Erzeugt einen Kurz-Hook (max 8 Woerter) via Claude Haiku."""
    body = {
        "model": "claude-haiku-4-5-20251001",
        "max_tokens": 60,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Schreibe eine packende Hook-Phrase fuer ein Social-Media-Bild. "
                    "Max 8 Woerter. Zeigt den konkreten Mehrwert. "
                    "Klingt wie eine starke Headline, nicht wie eine Zusammenfassung. "
                    "Schweizer Hochdeutsch (ss statt scharfes-S).\n\n"
                    f"Motiv: {motif}\n\n"
                    "Antworte NUR mit der Hook-Phrase, kein Anfuehrungszeichen, kein Punkt am Ende."
                ),
            }
        ],
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": anthropic_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["content"][0]["text"].strip().strip("\"'.")


def generate_image(prompt: str, google_key: str) -> bytes:
    """Ruft Gemini 3 Pro Image Preview, mit Retry bei 429."""
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-3-pro-image-preview:generateContent"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "16:9"},
        },
    }
    last_err: Exception | None = None
    for attempt in range(4):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"x-goog-api-key": google_key, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 15 * (attempt + 1)
                logger.warning("Gemini 429 — warte %ds (Versuch %d/4)", wait, attempt + 1)
                time.sleep(wait)
                last_err = e
                continue
            raise
        for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
            if "inlineData" in part:
                return base64.b64decode(part["inlineData"]["data"])
        raise RuntimeError(f"Kein Bild in Gemini-Response: {str(data)[:300]}")
    raise RuntimeError("Gemini Rate-Limit nach 4 Versuchen") from last_err


# ── Output-Helfer ────────────────────────────────────────────────────────────


def _slug(text: str, max_len: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s or "grafik")[:max_len]


def write_branded_variants(image_bytes: bytes, motif: str, hook: str, source: str,
                            out_dir: Path) -> list[Path]:
    """Erzeugt Branded-Varianten via image_processor (lokal kopiert)."""
    from image_processor import create_variants  # type: ignore

    variants = create_variants(
        image_bytes,
        title=motif,
        hook=hook or "",
        source=source or "BEYONDER",
    )
    paths: list[Path] = []
    slug = _slug(motif)
    for key, data in variants.items():
        path = out_dir / f"{slug}_{key}_branded.jpg"
        path.write_bytes(data)
        paths.append(path)
    return paths


def write_clean_variants(image_bytes: bytes, motif: str, out_dir: Path) -> list[Path]:
    """Erzeugt saubere Crops in 16:9, 9:16, 4:5 ohne Branding."""
    from PIL import Image  # type: ignore
    from image_processor import FORMATS, _crop_to_fit  # type: ignore
    import io

    base = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    paths: list[Path] = []
    slug = _slug(motif)
    for key, (tw, th) in FORMATS.items():
        cropped = _crop_to_fit(base, tw, th)
        path = out_dir / f"{slug}_{key}_clean.jpg"
        cropped.save(path, format="JPEG", quality=92)
        paths.append(path)
    return paths


# ── CLI ──────────────────────────────────────────────────────────────────────


def main() -> int:
    parser = argparse.ArgumentParser(description="BEYONDER Grafik-Skill CLI")
    parser.add_argument("--motif", required=True, help="Motiv-Beschreibung")
    parser.add_argument("--hook", default=None, help="Hook-Text (max 8 Woerter)")
    parser.add_argument("--source", default="", help="Source-Chip-Text")
    parser.add_argument(
        "--mode",
        choices=["quick", "branded", "all"],
        default="quick",
        help="quick = nur 16:9 KI-Bild, branded = 3 Branded-Varianten, all = branded + clean",
    )
    parser.add_argument("--out", default="./out", help="Output-Verzeichnis")
    parser.add_argument("--auto-hook", action="store_true",
                        help="Hook via Claude Haiku generieren wenn nicht angegeben")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    anthropic_key = load_secret("ANTHROPIC_API_KEY")
    google_key = load_secret("GOOGLE_API_KEY")

    logger.info("Baue Imagen-Prompt fuer Motiv: %s", args.motif)
    prompt = build_imagen_prompt(args.motif, anthropic_key)
    logger.debug("Prompt: %s", prompt)

    logger.info("Generiere Bild via Gemini 3 Pro Image Preview...")
    image_bytes = generate_image(prompt, google_key)

    slug = _slug(args.motif)
    raw_path = out_dir / f"{slug}_16_9_raw.jpg"
    raw_path.write_bytes(image_bytes)
    logger.info("Roh-Bild gespeichert: %s", raw_path)

    if args.mode == "quick":
        print(str(raw_path))
        return 0

    hook = args.hook
    if not hook and args.auto_hook:
        logger.info("Generiere Hook via Claude Haiku...")
        hook = generate_hook(args.motif, anthropic_key)
        logger.info("Hook: %s", hook)

    if args.mode in ("branded", "all"):
        logger.info("Erstelle Branded-Varianten...")
        branded = write_branded_variants(image_bytes, args.motif, hook or "", args.source, out_dir)
        for p in branded:
            print(str(p))

    if args.mode == "all":
        logger.info("Erstelle Clean-Varianten...")
        clean = write_clean_variants(image_bytes, args.motif, out_dir)
        for p in clean:
            print(str(p))

    return 0


if __name__ == "__main__":
    sys.exit(main())

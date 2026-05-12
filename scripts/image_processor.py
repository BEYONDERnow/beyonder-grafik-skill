"""
BEYONDER Image Processor
Formate: 16:9 / 9:16 / 4:5 (KI-Bild + Branding) + 3 Clean-Varianten
Branding-Overlay: Source-Chip · Hook (Headline) · Trennlinie · Key-Takeaway · Nummerierte Bullets · Logo
Schriften:
  Headline → Gilroy-Black   (Brand Guidelines: "Gilroy Black", Bold/Black)
  Body     → Montserrat-Regular
"""
import io
import math
import logging
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

logger = logging.getLogger(__name__)

_BASE = (
    "/Users/beyclawd/Library/CloudStorage/"
    "GoogleDrive-chris@beyonder.ch/Meine Ablage/"
    "Marketing/Corporate Design/"
)
LOGO_PATH     = _BASE + "Logo/4x/BEYONDER_Logo_DarkBG_Full_standard@4x.png"
FONT_HEADLINE = _BASE + "Fonts/Headline/Gilroy/Alle Schriftschnitte/Gilroy-Black.otf"
FONT_BODY     = _BASE + "Fonts/Body/Montserrat/Montserrat-Regular.ttf"

# ── Font-Verifikation beim Import ─────────────────────────────────────────────
try:
    _test = ImageFont.truetype(FONT_HEADLINE, 12)
    logger.info(f"Headline-Font geladen: {_test.getname()}")
except Exception as _e:
    logger.error(f"HEADLINE FONT FEHLER: {_e}")
try:
    _test2 = ImageFont.truetype(FONT_BODY, 12)
    logger.info(f"Body-Font geladen: {_test2.getname()}")
except Exception as _e:
    logger.error(f"BODY FONT FEHLER: {_e}")

BRAND_BG          = (16,  30,  53)   # #101E35  Midnight Blue (dunkle Ecken)
BRAND_BLUE        = (0,   85, 117)   # #005575  Primary Blue (Haupt-Hintergrund)
BRAND_TEAL        = (51, 208, 153)   # #33D099  Aquamarine
BRAND_ORANGE      = (255, 146,  32)  # #FF9220  Dark Orange
BRAND_GOLD        = (252, 192,   1)  # #FCC001  Gold Orange / Warning
BRAND_ERROR       = (227,  58,  78)  # #E33A4E  Error Red
BRAND_PINK        = (227,  58, 116)  # #E33A74  Deep Pink
BRAND_WHITE       = (255, 255, 255)
BRAND_GREY        = (221, 225, 230)  # #DDE1E6
BRAND_DARK        = (26,  46,  80)   # leicht helleres BG für Callouts


FORMATS = {
    "16_9": (1280,  720),
    "9_16": ( 720, 1280),
    "4_5":  (1080, 1350),
}
# ── Font-Helfer ───────────────────────────────────────────────────────────────

def _fh(size: int) -> ImageFont.FreeTypeFont:
    """Gilroy-Black (Headline)."""
    return ImageFont.truetype(FONT_HEADLINE, size)


def _fb(size: int) -> ImageFont.FreeTypeFont:
    """Montserrat-Regular (Fliesstext)."""
    return ImageFont.truetype(FONT_BODY, size)


# ── Zeichen-Helfer ────────────────────────────────────────────────────────────

def _wrap_px(draw, text: str, font, max_w: int) -> list[str]:
    """Pixel-basierter Zeilenumbruch — keine Worttrennungen."""
    words = text.split()
    lines, cur = [], []
    for word in words:
        test = " ".join(cur + [word])
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w or not cur:
            cur.append(word)
        else:
            lines.append(" ".join(cur))
            cur = [word]
    if cur:
        lines.append(" ".join(cur))
    return lines


def _text_h(draw, text: str, font) -> int:
    """Höhe eines Textes in Pixeln."""
    return draw.textbbox((0, 0), text, font=font)[3]


def _round_corners(img: Image.Image, radius_frac: float = 0.18) -> Image.Image:
    img = img.convert("RGBA")
    radius = int(min(img.size) * radius_frac)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [(0, 0), (img.width - 1, img.height - 1)], radius=radius, fill=255
    )
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return img


def _paste_logo(img: Image.Image, logo_h: int, margin: int, right: bool = False):
    try:
        raw  = Image.open(LOGO_PATH).convert("RGBA")
        lw   = int(raw.width * logo_h / raw.height)
        logo = _round_corners(raw.resize((lw, logo_h), Image.LANCZOS))
        x    = img.width - margin - lw if right else margin
        img.paste(logo, (x, img.height - margin - logo_h), logo)
    except Exception as e:
        logger.warning(f"Logo konnte nicht eingefügt werden: {e}")


def _crop_to_fit(src: Image.Image, tw: int, th: int) -> Image.Image:
    sr = src.width / src.height
    tr = tw / th
    nw, nh = (int(th * sr), th) if sr > tr else (tw, int(tw / sr))
    r = src.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - tw) // 2, (nh - th) // 2
    return r.crop((x, y, x + tw, y + th))


def _draw_ghost_circle(draw, cx: int, cy: int, r: int, color: tuple, width: int = 4):
    """Grosse dekorative Kreiskontur (nicht gefüllt)."""
    draw.ellipse(
        [(cx - r, cy - r), (cx + r, cy + r)],
        outline=(*color[:3], 40),
        width=width,
    )


def _filled_circle_with_number(draw, cx: int, cy: int, r: int,
                                 color: tuple, number: int, font):
    """Ausgefüllter Kreis mit weisser Zahl darin."""
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], fill=color)
    n = str(number)
    bbox = draw.textbbox((0, 0), n, font=font)
    nw, nh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        (cx - nw // 2, cy - nh // 2 - 2),
        n, font=font, fill=BRAND_WHITE,
    )


def _draw_hexagon(draw, cx: int, cy: int, r: int,
                  fill=None, outline=None, width: int = 2):
    """Reguläres Hexagon ('pointy top' — Spitzen oben/unten)."""
    pts = [
        (int(cx + r * math.cos(math.radians(60 * i - 30))),
         int(cy + r * math.sin(math.radians(60 * i - 30))))
        for i in range(6)
    ]
    if fill:
        draw.polygon(pts, fill=fill)
    if outline:
        for j in range(6):
            draw.line([pts[j], pts[(j + 1) % 6]], fill=outline, width=width)


# ── KI-Bild Branding-Overlay ──────────────────────────────────────────────────

def _apply_branding(
    img: Image.Image,
    hook: str,
    source: str = "",
    key_takeaway: str = "",      # wird ignoriert (Kompatibilität)
    key_points: list[str] | None = None,  # wird ignoriert (Kompatibilität)
) -> Image.Image:
    """
    Magazine-Cover-Overlay: NUR Hook + Source-Chip + Logo.
    KI-Bild bleibt zu ~70% sichtbar. Dunkler Gradient nur untere 35%.
    Teal-Akzentlinie markiert den Übergang. Logo unten rechts.
    Grösste Hook-Schrift: ref//7 (~103px bei 720px, ~154px bei 1080px).
    Kurze Zeilen (62% Breite landscape, 80% portrait) für Plakat-Wirkung.
    """
    img   = img.convert("RGBA")
    w, h  = img.size
    ref   = min(w, h)
    ratio = w / h
    is_landscape = ratio > 1.2

    # Layout-Metriken
    margin  = max(48, ref // 16)
    logo_h  = max(44, ref // 14)
    gap     = max(8,  ref // 80)

    # Schriftgrössen
    sz_chip = max(20, ref // 28)    # Fix 1: war max(14, ref//42) — zu klein
    font_chip = _fb(sz_chip)

    # Fix 2: Adaptive Hook-Schrift — volle Breite, kein Abschneiden
    hook_max_w = w - 2 * margin     # volle Breite statt 62%
    _m = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sz_hook = ref // 7              # Start: ~103px bei 720ref
    while sz_hook > max(48, ref // 12):
        font_hook = _fh(sz_hook)
        if not hook or len(_wrap_px(_m, hook, font_hook, hook_max_w)) <= 2:
            break
        sz_hook -= 4
    font_hook  = _fh(sz_hook)
    hook_lines = _wrap_px(_m, hook, font_hook, hook_max_w)[:3] if hook else []
    lh_hook    = _text_h(_m, "Agyj", font_hook)

    # Chip-Höhe
    chip_h = 0
    if source:
        chip_h = _text_h(_m, "X", font_chip) + gap * 2

    # Inhaltshöhe (chip + hook)
    total_h = 0
    if chip_h:
        total_h += chip_h + gap
    total_h += len(hook_lines) * (lh_hook + gap // 2)
    if hook_lines:
        total_h += gap // 2

    # Untergrenze: knapp über Logo
    y_bottom  = h - margin - logo_h - gap
    y_content = y_bottom - total_h

    # Vignetten-Start: untere 35% (y0 = 65% von oben); ggf. höher wenn Inhalt es braucht
    y0 = min(int(h * 0.65), y_content - margin)
    y0 = max(0, y0)

    # Subtiler Gradient: Primary Blue, 0 → 120 alpha (Bild bleibt hell)
    ov  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dov = ImageDraw.Draw(ov)
    for y in range(y0, h):
        a = int(120 * (y - y0) / (h - y0))
        dov.line([(0, y), (w, y)], fill=(*BRAND_BLUE, a))
    img = Image.alpha_composite(img, ov)
    draw = ImageDraw.Draw(img)

    # Logo unten rechts
    _paste_logo(img, logo_h, margin, right=True)

    # ── Inhalt zeichnen ─────────────────────────────────────────────────────
    y = y_content

    # Kategorie-Chip (orange Pill, kleiner)
    if source:
        ct  = source.upper()
        cb  = draw.textbbox((0, 0), ct, font=font_chip)
        cw  = cb[2] - cb[0] + gap * 4   # mehr Whitespace
        ch  = cb[3] - cb[1] + gap * 2   # mehr Whitespace
        draw.rounded_rectangle(
            [(margin, y), (margin + cw, y + ch)],
            radius=ch // 2, fill=BRAND_ORANGE,
        )
        draw.text(
            (margin + gap * 2, y + (ch - (cb[3] - cb[1])) // 2 - cb[1]),
            ct, font=font_chip, fill=BRAND_BG,   # dunkelblau statt weiss
        )
        y += ch + gap

    # Hook-Text (Gilroy-Black, riesig, weiss mit weichem Schatten)
    shadow_off  = max(3, ref // 200)
    blur_radius = max(6, ref // 100)
    for line in hook_lines:
        # Schatten: separates Layer → Gaussian Blur → compositen
        shad = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shad).text(
            (margin + shadow_off, y + shadow_off), line,
            font=font_hook, fill=(*BRAND_BG, 200),
        )
        img = Image.alpha_composite(img, shad.filter(ImageFilter.GaussianBlur(blur_radius)))
        draw = ImageDraw.Draw(img)
        draw.text((margin, y), line, font=font_hook, fill=BRAND_WHITE)
        y += lh_hook + gap // 2

    return img.convert("RGB")


# ── Haupt-Funktion ────────────────────────────────────────────────────────────

def create_variants(
    image_bytes: bytes,
    title: str,
    key_takeaway: str = "",
    key_information: list[str] | None = None,
    hook: str = "",
    source: str = "",
) -> dict[str, bytes]:
    """
    Erstellt 3 Branded-Varianten (16:9, 9:16, 4:5):
    KI-Bild + Branding-Overlay mit Hook, Key Takeaway, nummerierten Bullets, Logo.
    """
    base       = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    hook_txt   = hook or title
    key_points = (key_information or [])[:3]
    variants: dict[str, bytes] = {}

    for key, (tw, th) in FORMATS.items():
        cropped = _crop_to_fit(base, tw, th)
        branded = _apply_branding(
            cropped, hook_txt, source,
            key_takeaway=key_takeaway,
            key_points=key_points,
        )
        buf = io.BytesIO()
        branded.save(buf, format="JPEG", quality=92)
        variants[key] = buf.getvalue()

    return variants

#!/usr/bin/env python3
"""Génère les images de partage (Open Graph) des fiches.

Source unique de vérité : le bloc ``share`` de chaque fiche dans ``fiches.js``.
Un court extrait Node lit ce registre et renvoie les métadonnées en JSON, puis
Pillow compose une vignette 1200x630 (gradient d'accent + logo OM + nom du site
+ titre de la fiche) dans ``assets/og/fiches/<slug>.png``.

Usage :
    python3 tools/generate_fiche_og.py [--fonts <dossier_ttf>]

Les images produites sont versionnées : les robots des réseaux sociaux ne
lisent pas le JavaScript, l'aperçu doit donc être un fichier statique.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "og", "fiches")
WIDTH, HEIGHT = 1200, 630

# Dégradés de partage par mode (palette mobilité) : (sombre, clair).
# On reste dans la moitié foncée de chaque teinte pour garder le titre blanc lisible.
ACCENTS = {
    "velo": ("#1f6e51", "#3fa37d"),
    "pietons": ("#4e6b1d", "#7f9c43"),
    "transit": ("#18465f", "#2a6f97"),
    "automobile": ("#3a424b", "#5b6670"),
    "contribuer": ("#0e2336", "#16324f"),
}
DEFAULT_ACCENT = ACCENTS["velo"]

SITE_NAME = "L'Observatoire de la mobilité durable"
SITE_URL = "observatoiremobilite.ca"

FONT_DIRS = [
    "/mnt/skills/examples/canvas-design/canvas-fonts",
    "/usr/share/fonts",
]
FONT_BOLD = "WorkSans-Bold.ttf"
FONT_REGULAR = "WorkSans-Regular.ttf"


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def find_font(name: str, fonts_dir: str | None) -> str:
    candidates = [fonts_dir] if fonts_dir else []
    candidates += FONT_DIRS
    for base in candidates:
        if not base:
            continue
        path = os.path.join(base, name)
        if os.path.exists(path):
            return path
    raise SystemExit(
        f"Police introuvable : {name}. Indiquez un dossier avec --fonts."
    )


def read_fiches() -> list[dict]:
    """Renvoie la liste des blocs ``share`` du registre via Node."""
    script = (
        "const fs=require('fs');"
        "const window={};"
        "eval(fs.readFileSync(process.argv[1],'utf8'));"
        "const fiches=(window.OBS_FICHES&&window.OBS_FICHES.fiches)||{};"
        "const out=Object.entries(fiches)"
        ".filter(([,f])=>f&&f.share)"
        ".map(([id,f])=>Object.assign({id},f.share));"
        "process.stdout.write(JSON.stringify(out));"
    )
    result = subprocess.run(
        ["node", "-e", script, os.path.join(ROOT, "fiches.js")],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def linear_gradient(dark: str, light: str) -> Image.Image:
    """Gradient diagonal sombre -> clair."""
    top = hex_to_rgb(dark)
    bottom = hex_to_rgb(light)
    base = Image.new("RGB", (WIDTH, HEIGHT))
    px = base.load()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            t = (x / WIDTH * 0.35) + (y / HEIGHT * 0.65)
            px[x, y] = (
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            )
    return base


def rounded_rect(draw, box, radius, fill):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_tracked(draw, pos, text, font, fill, tracking):
    x, y = pos
    for char in text:
        draw.text((x, y), char, font=font, fill=fill)
        x += draw.textlength(char, font=font) + tracking


def render(share: dict, bold_path: str, regular_path: str) -> str:
    accent = ACCENTS.get(share.get("page"), DEFAULT_ACCENT)
    img = linear_gradient(*accent).convert("RGBA")
    draw = ImageDraw.Draw(img)

    margin = 84
    accent_dark = hex_to_rgb(accent[0])

    # --- En-tête : logo OM (puce blanche, OM en couleur d'accent) + nom du site ---
    chip = 92
    chip_box = (margin, margin, margin + chip, margin + chip)
    rounded_rect(draw, chip_box, 22, fill=(255, 255, 255, 255))
    logo_font = ImageFont.truetype(bold_path, 44)
    lw = draw.textlength("OM", font=logo_font)
    lb = logo_font.getbbox("OM")
    draw.text(
        (margin + (chip - lw) / 2, margin + (chip - (lb[3] - lb[1])) / 2 - lb[1]),
        "OM",
        font=logo_font,
        fill=accent_dark + (255,),
    )
    name_font = ImageFont.truetype(bold_path, 30)
    nb = name_font.getbbox(SITE_NAME)
    draw.text(
        (margin + chip + 28, margin + (chip - (nb[3] - nb[1])) / 2 - nb[1]),
        SITE_NAME,
        font=name_font,
        fill=(255, 255, 255, 240),
    )

    # --- Eyebrow (lettrage espacé, majuscules) ---
    eyebrow = (share.get("eyebrow") or "").upper()
    eyebrow_font = ImageFont.truetype(bold_path, 26)
    draw_tracked(
        draw, (margin, 252), eyebrow, eyebrow_font, (255, 255, 255, 210), 2.5
    )

    # --- Titre : taille adaptative pour tenir dans la bande disponible ---
    title = share.get("title") or ""
    foot_y = HEIGHT - margin
    band_top, band_bottom = 312, foot_y - 44
    band_h = band_bottom - band_top
    for size in (66, 60, 54, 48, 44):
        title_font = ImageFont.truetype(bold_path, size)
        lines = wrap_text(title, title_font, WIDTH - margin * 2, draw)
        line_h = round(size * 1.12)
        if len(lines) * line_h <= band_h:
            break
    total_h = len(lines) * line_h
    y = band_top + max(0, (band_h - total_h) / 2)
    for line in lines:
        draw.text((margin, y), line, font=title_font, fill=(255, 255, 255, 255))
        y += line_h

    # --- Pied : trait + domaine ---
    foot_y = HEIGHT - margin
    draw.line(
        [(margin, foot_y - 14), (margin + 64, foot_y - 14)],
        fill=(255, 255, 255, 150),
        width=4,
    )
    url_font = ImageFont.truetype(regular_path, 28)
    draw.text((margin, foot_y), SITE_URL, font=url_font, fill=(255, 255, 255, 210))

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, f"{share['slug']}.png")
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", help="Dossier contenant les .ttf Work Sans")
    args = parser.parse_args()

    bold = find_font(FONT_BOLD, args.fonts)
    regular = find_font(FONT_REGULAR, args.fonts)

    fiches = read_fiches()
    if not fiches:
        print("Aucune fiche avec bloc share trouvée.", file=sys.stderr)
        return 1

    for share in fiches:
        if not share.get("slug"):
            continue
        path = render(share, bold, regular)
        print(f"✓ {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

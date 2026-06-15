#!/usr/bin/env python3
"""Generate branded 1200x630 social share images (og:image) for each page.

Renders an inline HTML template with Playwright (Chromium) and screenshots it.
Run with a Python that has playwright installed, e.g.:
    ~/.claude-tools/pw-venv/bin/python scripts/build_og_images.py

Outputs to assets/og/<slug>.png plus assets/og/apple-touch-icon.png.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    raise SystemExit(
        "playwright is required: pip install playwright && python -m playwright install chromium"
    )

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/og"

INK = "#17211d"
MUTED = "#62736c"
LINE = "#d5ded8"

PAGES = [
    dict(
        slug="index",
        accent="#137a5d",
        eyebrow="Tableau de bord territorial",
        title="L'Observatoire de la mobilité durable",
        desc="Analyses locales de mobilité : vélo en libre partage, sécurité piétonne et dangerosité automobile.",
        stat=None,
    ),
    dict(
        slug="velo",
        accent="#137a5d",
        eyebrow="Vélo en libre partage",
        title="BIXI et àVélo, par ville",
        desc="Trajets annuels, moyennes glissantes, couverture par arrondissement et flux animés.",
        stat="14,2 M de trajets BIXI en 2025",
    ),
    dict(
        slug="pietons",
        accent="#2f6f9f",
        eyebrow="Piétons",
        title="Sécurité autour des lieux pour aînés",
        desc="Collisions piétonnes, rayons d'exposition, axes et lieux les plus sensibles.",
        stat="2 026 collisions à 250 m des résidences (2012-2021)",
    ),
    dict(
        slug="automobile",
        accent="#c8473a",
        eyebrow="Dangerosité automobile",
        title="Quand le véhicule monte, la gravité monte",
        desc="Hauteur des véhicules et létalité pour les piétons et cyclistes (SAAQ 2012-2022).",
        stat="Véhicule ≥ 180 cm : 1,6× plus mortel pour les piétons",
    ),
]

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def card_html(p: dict) -> str:
    accent = p["accent"]
    stat = (
        f'<div class="stat"><span class="dot"></span>{escape(p["stat"])}</div>'
        if p.get("stat")
        else ""
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
  * {{ margin: 0; box-sizing: border-box; }}
  html, body {{ width: 1200px; height: 630px; }}
  .card {{
    position: relative; width: 1200px; height: 630px; overflow: hidden;
    padding: 80px; display: flex; flex-direction: column;
    font-family: {FONT}; color: {INK};
    background:
      radial-gradient(1100px 700px at 0% 0%, {accent}1f, transparent 55%),
      linear-gradient(180deg, #ffffff, #f3f7f5);
  }}
  .bar {{ position: absolute; top: 0; left: 0; right: 0; height: 14px; background: {accent}; }}
  .brand {{ display: flex; align-items: center; gap: 18px; }}
  .mark {{
    width: 64px; height: 64px; border-radius: 16px; display: flex;
    align-items: center; justify-content: center; color: #fff;
    font-weight: 900; font-size: 24px; letter-spacing: .5px;
    background: linear-gradient(145deg, #0f4f40, #137a5d);
    box-shadow: 0 10px 22px rgba(15,79,64,.22);
  }}
  .brand b {{ font-size: 28px; font-weight: 800; }}
  .body {{ margin-top: auto; }}
  .eyebrow {{
    color: {accent}; font-size: 24px; font-weight: 900;
    text-transform: uppercase; letter-spacing: .08em; margin-bottom: 18px;
  }}
  h1 {{ font-size: 66px; line-height: 1.04; font-weight: 800; max-width: 1000px; }}
  .desc {{ margin-top: 22px; font-size: 30px; line-height: 1.4; color: {MUTED}; max-width: 920px; }}
  .stat {{
    display: inline-flex; align-items: center; gap: 12px; margin-top: 30px;
    padding: 14px 22px; border: 1px solid {LINE}; border-radius: 999px;
    background: #fff; font-size: 26px; font-weight: 700;
  }}
  .dot {{ width: 14px; height: 14px; border-radius: 50%; background: {accent}; }}
  .foot {{
    position: absolute; right: 80px; bottom: 64px;
    color: {MUTED}; font-size: 24px; font-weight: 700;
  }}
</style></head><body>
  <div class="card">
    <div class="bar"></div>
    <div class="brand"><div class="mark">OM</div><b>L'Observatoire de la mobilité durable</b></div>
    <div class="body">
      <div class="eyebrow">{escape(p["eyebrow"])}</div>
      <h1>{escape(p["title"])}</h1>
      <div class="desc">{escape(p["desc"])}</div>
      {stat}
    </div>
    <div class="foot">observatoiremobilite.ca</div>
  </div>
</body></html>"""


ICON_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
  * { margin: 0; }
  html, body { width: 180px; height: 180px; }
  .i {
    width: 180px; height: 180px; display: flex; align-items: center; justify-content: center;
    color: #fff; font-weight: 900; font-size: 72px; letter-spacing: 1px;
    font-family: Inter, Helvetica, Arial, sans-serif;
    background: linear-gradient(145deg, #0f4f40, #137a5d);
  }
</style></head><body><div class="i">OM</div></body></html>"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for p in PAGES:
            page = browser.new_page(viewport={"width": 1200, "height": 630})
            page.set_content(card_html(p), wait_until="networkidle")
            page.screenshot(path=str(OUT / f"{p['slug']}.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            page.close()
            print(f"og  {p['slug']:12s} -> {OUT / (p['slug'] + '.png')}")

        page = browser.new_page(viewport={"width": 180, "height": 180})
        page.set_content(ICON_HTML, wait_until="networkidle")
        page.screenshot(path=str(OUT / "apple-touch-icon.png"), clip={"x": 0, "y": 0, "width": 180, "height": 180})
        page.close()
        print(f"icon apple-touch -> {OUT / 'apple-touch-icon.png'}")
        browser.close()


if __name__ == "__main__":
    main()

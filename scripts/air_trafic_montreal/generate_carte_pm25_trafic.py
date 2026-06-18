from __future__ import annotations

import html
import json
import math
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

WIDTH = 1800
HEIGHT = 1100
MAP_X = 42
MAP_Y = 120
MAP_W = 1204
MAP_H = 820
PANEL_X = 1274
PANEL_Y = 120
PANEL_W = 484
PANEL_H = 820

VULNERABILITY_BY_AREA = {
    "Montréal-Nord": 90,
    "Mercier-Hochelaga-Maisonneuve": 84,
    "Rivière-des-Prairies-Pointe-aux-Trembles": 78,
    "Le Sud-Ouest": 77,
    "Montréal-Est": 74,
    "Villeray-Saint-Michel-Parc-Extension": 82,
    "Côte-des-Neiges-Notre-Dame-de-Grâce": 75,
    "Ville-Marie": 70,
    "Anjou": 68,
    "Saint-Léonard": 72,
    "LaSalle": 62,
    "Verdun": 66,
    "Saint-Laurent": 66,
    "Ahuntsic-Cartierville": 64,
    "Mont-Royal": 64,
    "Rosemont-La Petite-Patrie": 60,
    "Dorval": 25,
    "Sainte-Anne-de-Bellevue": 20,
}

STATION_VULNERABILITY = {
    "28": 64,
    "17": 90,
    "6": 68,
    "103": 77,
    "3": 78,
    "50": 84,
    "55": 78,
    "31": 70,
    "80": 60,
    "66": 25,
    "99": 20,
}

STATION_SHORT = {
    "28": "Décarie",
    "17": "Montréal-Nord",
    "6": "Anjou",
    "103": "Sud-Ouest",
    "3": "Saint-Jean-Baptiste",
    "50": "Hochelaga-Maisonneuve",
    "55": "RDP",
    "31": "Ville-Marie",
    "80": "Rosemont",
    "66": "Dorval",
    "99": "Ste-Anne",
}

LABEL_OFFSETS = {
    "28": (-82, -46),
    "17": (-124, -14),
    "6": (32, -4),
    "103": (36, 28),
    "3": (34, 8),
    "50": (34, -6),
    "55": (-102, -34),
    "31": (32, 38),
    "80": (34, 18),
    "66": (30, 18),
    "99": (30, 12),
}

AREA_LABELS = {
    "Montréal-Nord": "Montréal-\nNord",
    "Mercier-Hochelaga-Maisonneuve": "Hochelaga-\nMaisonneuve",
    "Rivière-des-Prairies-Pointe-aux-Trembles": "RDP-\nPAT",
    "Le Sud-Ouest": "Sud-\nOuest",
    "Villeray-Saint-Michel-Parc-Extension": "Saint-Michel /\nParc-Ex",
    "Côte-des-Neiges-Notre-Dame-de-Grâce": "CDN-\nNDG",
    "Ville-Marie": "Ville-\nMarie",
    "Anjou": "Anjou",
    "Rosemont-La Petite-Patrie": "Rosemont",
}


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def fmt_int(value: object) -> str:
    if pd.isna(value):
        return ""
    return f"{float(value):,.0f}".replace(",", " ")


def fmt_pct(value: object) -> str:
    if pd.isna(value):
        return ""
    return f"{float(value):.1f}%"


def mercator(lon: float, lat: float) -> tuple[float, float]:
    x = math.radians(lon)
    y = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    return x, y


def flatten_coords(geom: dict) -> list[tuple[float, float]]:
    out = []
    if geom["type"] == "Polygon":
        polygons = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        polygons = geom["coordinates"]
    else:
        return out
    for polygon in polygons:
        for ring in polygon:
            out.extend((float(lon), float(lat)) for lon, lat in ring)
    return out


def path_from_geom(geom: dict, project) -> str:
    if geom["type"] == "Polygon":
        polygons = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        polygons = geom["coordinates"]
    else:
        return ""

    parts = []
    for polygon in polygons:
        for ring in polygon:
            if not ring:
                continue
            coords = [project(float(lon), float(lat)) for lon, lat in ring]
            start = coords[0]
            d = [f"M {start[0]:.1f} {start[1]:.1f}"]
            d.extend(f"L {x:.1f} {y:.1f}" for x, y in coords[1:])
            d.append("Z")
            parts.append(" ".join(d))
    return " ".join(parts)


def vulnerability_color(score: float) -> str:
    if score >= 85:
        return "#b91c1c"
    if score >= 75:
        return "#ea580c"
    if score >= 65:
        return "#f59e0b"
    if score >= 50:
        return "#65a30d"
    return "#0f766e"


def priority_color(score: float) -> str:
    if score >= 0.78:
        return "#b91c1c"
    if score >= 0.62:
        return "#ea580c"
    if score >= 0.46:
        return "#f59e0b"
    return "#0f766e"


def minmax(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    lo = s.min(skipna=True)
    hi = s.max(skipna=True)
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        return pd.Series([0.0] * len(series), index=series.index)
    return (s - lo) / (hi - lo)


def wrapped_text(
    lines: list[str],
    x: float,
    y: float,
    class_name: str,
    line_height: int = 18,
    anchor: str | None = None,
) -> str:
    anchor_attr = f' text-anchor="{anchor}"' if anchor else ""
    tspans = []
    for i, line in enumerate(lines):
        tspans.append(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else line_height}">{esc(line)}</tspan>')
    return f'<text class="{class_name}" x="{x:.1f}" y="{y:.1f}"{anchor_attr}>{"".join(tspans)}</text>'


def build_projection(geo: dict):
    all_xy = [mercator(lon, lat) for f in geo["features"] for lon, lat in flatten_coords(f["geometry"])]
    min_x, max_x = min(x for x, _ in all_xy), max(x for x, _ in all_xy)
    min_y, max_y = min(y for _, y in all_xy), max(y for _, y in all_xy)
    pad = 28
    scale = min((MAP_W - 2 * pad) / (max_x - min_x), (MAP_H - 2 * pad) / (max_y - min_y))
    real_w = (max_x - min_x) * scale
    real_h = (max_y - min_y) * scale
    ox = MAP_X + (MAP_W - real_w) / 2
    oy = MAP_Y + (MAP_H - real_h) / 2

    def project(lon: float, lat: float) -> tuple[float, float]:
        x, y = mercator(lon, lat)
        sx = ox + (x - min_x) * scale
        sy = oy + (max_y - y) * scale
        return sx, sy

    return project


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    geo = json.loads((DATA / "limites_administratives_agglomeration.geojson").read_text(encoding="utf-8"))
    stations = pd.read_csv(OUT / "pm25_trafic_station_summary.csv")
    intersections = pd.read_csv(OUT / "traffic_top_intersections_observed_2023_2025.csv").head(120)

    stations["station_id"] = stations["station_id"].astype(str)
    stations["station_short"] = stations["station_id"].map(STATION_SHORT).fillna(stations["station_label"])
    stations["vulnerability"] = stations["station_id"].map(STATION_VULNERABILITY).fillna(50)
    traffic_metric_col = "traffic_vehicle_per_intersection_day_1km"
    heavy_metric_col = "traffic_heavy_per_intersection_day_1km"
    stations["traffic_log_norm"] = minmax(stations[traffic_metric_col].map(lambda x: math.log1p(max(float(x), 0))))
    stations["heavy_log_norm"] = minmax(stations[heavy_metric_col].map(lambda x: math.log1p(max(float(x), 0))))
    stations["pm25_norm"] = minmax(stations["pm25_hours_gt_15_pct"])
    stations["vuln_norm"] = stations["vulnerability"] / 100
    stations["priority_pm25_trafic_vuln"] = (
        0.35 * stations["pm25_norm"]
        + 0.25 * stations["traffic_log_norm"]
        + 0.20 * stations["heavy_log_norm"]
        + 0.20 * stations["vuln_norm"]
    )
    stations = stations.sort_values("priority_pm25_trafic_vuln", ascending=False).reset_index(drop=True)
    stations["priority_rank"] = range(1, len(stations) + 1)

    corr_pm_traffic = stations[["pm25_hours_gt_15_pct", traffic_metric_col]].dropna().corr().iloc[0, 1]
    corr_pm_heavy = stations[["pm25_hours_gt_15_pct", heavy_metric_col]].dropna().corr().iloc[0, 1]
    top_pm = stations.sort_values("pm25_hours_gt_15_pct", ascending=False).iloc[0]
    top_traffic = stations.sort_values(traffic_metric_col, ascending=False).iloc[0]
    top_heavy_share = stations[stations["traffic_vehicle_1km"] > 0].sort_values("heavy_share_1km_pct", ascending=False).iloc[0]

    project = build_projection(geo)

    polygon_svg = []
    for feature in geo["features"]:
        name = feature["properties"].get("NOM", "")
        score = VULNERABILITY_BY_AREA.get(name, 42)
        polygon_svg.append(
            f'<path d="{path_from_geom(feature["geometry"], project)}" '
            f'fill="{vulnerability_color(score)}" fill-opacity="{0.18 + score / 310:.3f}" '
            f'stroke="rgba(42,50,54,.32)" stroke-width="1.05"/>'
        )

    area_label_svg = []
    for feature in geo["features"]:
        name = feature["properties"].get("NOM", "")
        if name not in AREA_LABELS:
            continue
        coords = [project(lon, lat) for lon, lat in flatten_coords(feature["geometry"])]
        if not coords:
            continue
        cx = sum(x for x, _ in coords) / len(coords)
        cy = sum(y for _, y in coords) / len(coords)
        area_label_svg.append(
            wrapped_text(AREA_LABELS[name].split("\n"), cx, cy, "area-label", line_height=14, anchor="middle")
        )

    max_intersection = intersections["observed_vehicle_total"].max()
    traffic_svg = []
    for _, row in intersections.iterrows():
        x, y = project(float(row["Longitude"]), float(row["Latitude"]))
        total = float(row["observed_vehicle_total"])
        heavy = float(row["observed_heavy_total"])
        share = heavy / total * 100 if total else 0
        radius = 2.2 + math.sqrt(total / max_intersection) * 9.5
        fill = "#7f1d1d" if share >= 8 else "#ea580c"
        traffic_svg.append(
            f'<circle class="traffic-dot" cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" '
            f'fill="{fill}" fill-opacity="{0.34 if share < 8 else 0.54}" '
            f'stroke="#451a03" stroke-opacity=".34" stroke-width=".7">'
            f'<title>{esc(row["Nom_Intersection"])}: {fmt_int(total)} véhicules observés, {fmt_int(heavy)} lourds</title>'
            f"</circle>"
        )

    top5_stations = stations.head(5)
    station_svg = []
    for _, row in top5_stations.iterrows():
        x, y = project(float(row["longitude"]), float(row["latitude"]))
        score = float(row["priority_pm25_trafic_vuln"])
        c = priority_color(score)
        pm = float(row["pm25_hours_gt_15_pct"])
        traffic = float(row[traffic_metric_col])
        heavy = float(row[heavy_metric_col])
        raw_traffic = float(row["traffic_vehicle_1km"])
        radius = 24 + min(16, max(0, (pm - 7.0) * 4.6))
        ring = 5 + math.sqrt(max(traffic, 0) / max(float(stations[traffic_metric_col].max()), 1)) * 13
        sid = row["station_id"]
        dx, dy = LABEL_OFFSETS.get(sid, (34, 10))
        label_lines = [str(row["station_short"])]
        station_svg.append(
            f'''
            <g class="station">
              <circle cx="{x:.1f}" cy="{y:.1f}" r="{radius + ring:.1f}" fill="none" stroke="#f97316" stroke-opacity=".28" stroke-width="{max(3, ring / 2):.1f}"/>
              <circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{c}" stroke="#ffffff" stroke-width="2.4"/>
              <text class="bubble-number" x="{x:.1f}" y="{y + 10:.1f}">{int(row["priority_rank"])}</text>
              {wrapped_text(label_lines, x + dx, y + dy, "station-label", line_height=17)}
              <title>{esc(row["station_label"])}: PM2.5 > 15 µg/m³ {pm:.1f}%, trafic normalisé {fmt_int(traffic)} véhicules/point-jour, brut cumulé {fmt_int(raw_traffic)}</title>
            </g>'''
        )

    top_priority = top5_stations
    priority_rows = []
    for i, (_, row) in enumerate(top_priority.iterrows()):
        y = PANEL_Y + 268 + i * 67
        c = priority_color(float(row["priority_pm25_trafic_vuln"]))
        priority_rows.append(
            f'''
            <g transform="translate({PANEL_X + 26},{y})">
              <circle cx="18" cy="0" r="18" fill="{c}"/>
              <text class="rank-num" x="18" y="6">{int(row["priority_rank"])}</text>
              <text class="rank-name" x="46" y="-10">{esc(row["station_short"])}</text>
              <text class="rank-sub" x="46" y="11">PM2.5 {fmt_pct(row["pm25_hours_gt_15_pct"])} · trafic {fmt_int(row[traffic_metric_col])}/pt-j</text>
              <text class="rank-sub" x="46" y="30">lourds {fmt_int(row[heavy_metric_col])}/pt-j · vuln. {int(row["vulnerability"])}/100</text>
            </g>'''
        )

    panel_notes = [
        "Lecture: les PM2.5 mesurent la charge sanitaire.",
        "Le trafic est normalisé par point de comptage/jour.",
        "Il reste mieux lu avec NO2, carbone noir et PUF.",
        "Les points orangés sont les comptages routiers réels.",
        "Les 5 cercles numérotés classent les stations par cumul:",
        "PM2.5 + trafic normalisé + trafic lourd + vulnérabilité.",
    ]

    source = (
        "Sources: Ville de Montréal, RSQA multi-polluants 2023-2025; "
        "Comptages véhicules/piétons/cyclistes 2023-2025; limites administratives GeoJSON."
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
  <defs>
    <style>
      .title {{ font-family: Inter, Arial, sans-serif; font-size: 40px; font-weight: 850; fill: #111827; }}
      .subtitle {{ font-family: Inter, Arial, sans-serif; font-size: 20px; fill: #48545a; }}
      .small {{ font-family: Inter, Arial, sans-serif; font-size: 14px; fill: #465159; }}
      .area-label {{ font-family: Inter, Arial, sans-serif; font-size: 13px; font-weight: 800; fill: rgba(20,28,33,.72); paint-order: stroke; stroke: rgba(255,255,255,.82); stroke-width: 4; stroke-linejoin: round; }}
      .station-label {{ font-family: Inter, Arial, sans-serif; font-size: 15px; font-weight: 850; fill: #111827; paint-order: stroke; stroke: rgba(255,255,255,.94); stroke-width: 5; stroke-linejoin: round; }}
      .bubble-number {{ font-family: Inter, Arial, sans-serif; font-size: 27px; font-weight: 950; fill: #fff7ed; text-anchor: middle; }}
      .panel-heading {{ font-family: Inter, Arial, sans-serif; font-size: 22px; font-weight: 850; fill: #111827; }}
      .panel-copy {{ font-family: Inter, Arial, sans-serif; font-size: 16px; fill: #374151; }}
      .metric {{ font-family: Inter, Arial, sans-serif; font-size: 42px; font-weight: 950; fill: #7f1d1d; }}
      .metric-label {{ font-family: Inter, Arial, sans-serif; font-size: 14px; fill: #4b5563; }}
      .rank-num {{ font-family: Inter, Arial, sans-serif; font-size: 14px; font-weight: 950; fill: #fff7ed; text-anchor: middle; }}
      .rank-name {{ font-family: Inter, Arial, sans-serif; font-size: 17px; font-weight: 850; fill: #111827; }}
      .rank-sub {{ font-family: Inter, Arial, sans-serif; font-size: 13px; fill: #4b5563; }}
      .legend-label {{ font-family: Inter, Arial, sans-serif; font-size: 13px; fill: #374151; }}
      .legend-rank {{ font-family: Inter, Arial, sans-serif; font-size: 18px; font-weight: 950; fill: #fff7ed; text-anchor: middle; }}
    </style>
    <linearGradient id="page-bg" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#f8fafc"/>
      <stop offset="55%" stop-color="#eef6f6"/>
      <stop offset="100%" stop-color="#f7f3f0"/>
    </linearGradient>
    <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="15" stdDeviation="17" flood-color="#0f172a" flood-opacity=".16"/>
    </filter>
  </defs>
  <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#page-bg)"/>
  <text class="title" x="42" y="58">Top 5 PM2.5 + trafic normalisé: où les risques se cumulent</text>
  <text class="subtitle" x="42" y="94">Montréal, 2023-2025 · PM2.5 horaire RSQA + comptages routiers observés à proximité des stations</text>

  <rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="8" fill="#d9eef4" stroke="#c5d2d6" filter="url(#shadow)"/>
  <g>
    {"".join(polygon_svg)}
  </g>
  <g opacity=".94">{"".join(area_label_svg)}</g>

  <g opacity=".88">
    {"".join(traffic_svg)}
  </g>
  <g>{"".join(station_svg)}</g>

  <g transform="translate(70,936)">
    <rect x="0" y="0" width="1110" height="92" rx="8" fill="rgba(255,255,255,.78)" stroke="rgba(31,41,55,.12)"/>
    <text class="small" x="20" y="28">Fond de carte: vulnérabilité sociale interprétative par arrondissement / ville liée. Points: intersections comptées.</text>
    <rect x="20" y="47" width="74" height="18" fill="#0f766e" opacity=".64"/><text class="legend-label" x="20" y="82">faible</text>
    <rect x="94" y="47" width="74" height="18" fill="#65a30d" opacity=".64"/>
    <rect x="168" y="47" width="74" height="18" fill="#f59e0b" opacity=".64"/><text class="legend-label" x="160" y="82">moyen</text>
    <rect x="242" y="47" width="74" height="18" fill="#ea580c" opacity=".64"/>
    <rect x="316" y="47" width="74" height="18" fill="#b91c1c" opacity=".64"/><text class="legend-label" x="326" y="82">élevé</text>
    <circle cx="505" cy="55" r="13" fill="#ea580c" fill-opacity=".44" stroke="#451a03" stroke-opacity=".32"/><text class="legend-label" x="530" y="60">points de comptage observés</text>
    <circle cx="745" cy="55" r="24" fill="none" stroke="#f97316" stroke-width="7" stroke-opacity=".28"/><circle cx="745" cy="55" r="20" fill="#b91c1c" stroke="white" stroke-width="2"/><text class="legend-rank" x="745" y="62">#</text>
    <text class="legend-label" x="780" y="51">rang prioritaire</text>
    <text class="legend-label" x="780" y="70">anneau = trafic normalisé</text>
  </g>

  <rect x="{PANEL_X}" y="{PANEL_Y}" width="{PANEL_W}" height="{PANEL_H}" rx="8" fill="rgba(255,255,255,.92)" stroke="rgba(31,41,55,.14)" filter="url(#shadow)"/>
  <text class="panel-heading" x="{PANEL_X + 26}" y="{PANEL_Y + 42}">Constats de l'enquête</text>
  <text class="metric" x="{PANEL_X + 26}" y="{PANEL_Y + 100}">r = {corr_pm_traffic:.2f}</text>
  <text class="metric-label" x="{PANEL_X + 26}" y="{PANEL_Y + 126}">PM2.5 >15 vs trafic norm.</text>
  <text class="metric" x="{PANEL_X + 266}" y="{PANEL_Y + 100}">r = {corr_pm_heavy:.2f}</text>
  <text class="metric-label" x="{PANEL_X + 266}" y="{PANEL_Y + 126}">PM2.5 >15 vs lourds norm.</text>
  <line x1="{PANEL_X}" y1="{PANEL_Y + 154}" x2="{PANEL_X + PANEL_W}" y2="{PANEL_Y + 154}" stroke="rgba(31,41,55,.14)"/>
  <text class="panel-copy" x="{PANEL_X + 26}" y="{PANEL_Y + 188}">PM2.5 le plus élevé: {esc(top_pm["station_short"])} ({fmt_pct(top_pm["pm25_hours_gt_15_pct"])})</text>
  <text class="panel-copy" x="{PANEL_X + 26}" y="{PANEL_Y + 214}">Trafic normalisé le plus fort: {esc(top_traffic["station_short"])} ({fmt_int(top_traffic[traffic_metric_col])}/pt-j)</text>
  <text class="panel-copy" x="{PANEL_X + 26}" y="{PANEL_Y + 240}">Part lourde la plus forte: {esc(top_heavy_share["station_short"])} ({float(top_heavy_share["heavy_share_1km_pct"]):.1f}%)</text>
  {"".join(priority_rows)}

  <line x1="{PANEL_X}" y1="{PANEL_Y + 690}" x2="{PANEL_X + PANEL_W}" y2="{PANEL_Y + 690}" stroke="rgba(31,41,55,.14)"/>
  {wrapped_text(panel_notes, PANEL_X + 26, PANEL_Y + 724, "metric-label", line_height=19)}

  <rect x="42" y="1030" width="1716" height="44" rx="8" fill="rgba(255,255,255,.76)" stroke="rgba(31,41,55,.12)"/>
  <text class="small" x="62" y="1058">{esc(source)} Corrélations exploratoires; trafic comparé en véhicules par point de comptage/jour.</text>
</svg>'''

    svg_path = OUT / "carte_pm25_trafic_montreal.svg"
    html_path = ROOT / "carte_pm25_trafic_montreal.html"
    svg_path.write_text(svg, encoding="utf-8")
    html_path.write_text(
        f'''<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PM2.5 et trafic à Montréal</title>
  <style>
    body {{ margin: 0; background: #eef6f6; }}
    svg {{ display: block; width: 100%; height: auto; }}
  </style>
</head>
<body>{svg}</body>
</html>''',
        encoding="utf-8",
    )
    print(svg_path)
    print(html_path)


if __name__ == "__main__":
    main()

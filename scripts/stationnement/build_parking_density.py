#!/usr/bin/env python3
"""Densité de stationnement hors rue — agrégation des polygones OSM en hexagones.

Entrée  : les JSON Overpass produits par fetch_osm_parking.py
Sortie  : data/processed/stationnement/densite_stationnement_hex.json

Méthode
-------
1. Chaque aire de stationnement OSM (way fermé ou relation multipolygone) est
   projetée en mètres (azimutale équidistante locale) et son aire calculée.
2. Le nombre de places est lu dans le tag `capacity` quand il existe ; sinon il
   est estimé par aire / (m² par place), le ratio étant calibré sur les
   stationnements qui portent un `capacity` fiable.
3. Chaque polygone est rasterisé (balayage par lignes) et son aire + ses places
   sont réparties entre les hexagones qu'il recouvre : un grand centre
   commercial se répartit sur plusieurs cellules au lieu d'être imputé à son
   centroïde.
"""
import json, math, os, sys, statistics, collections

R_EARTH = 6371008.8
LAT0, LON0 = 45.55, -73.70          # centre de projection (île de Montréal)
HEX_R = 200.0                        # rayon (centre→sommet) des hexagones, m
SAMPLE_STEP = 8.0                    # pas de rasterisation, m

# ---------------------------------------------------------------- projection
_lat0, _lon0 = math.radians(LAT0), math.radians(LON0)
_sin0, _cos0 = math.sin(_lat0), math.cos(_lat0)


def fwd(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    dl = lo - _lon0
    cosc = _sin0 * math.sin(la) + _cos0 * math.cos(la) * math.cos(dl)
    cosc = max(-1.0, min(1.0, cosc))
    c = math.acos(cosc)
    k = 1.0 if c < 1e-12 else c / math.sin(c)
    x = R_EARTH * k * math.cos(la) * math.sin(dl)
    y = R_EARTH * k * (_cos0 * math.sin(la) - _sin0 * math.cos(la) * math.cos(dl))
    return x, y


def inv(x, y):
    rho = math.hypot(x, y)
    if rho < 1e-9:
        return LAT0, LON0
    c = rho / R_EARTH
    sc, cc = math.sin(c), math.cos(c)
    lat = math.asin(cc * _sin0 + y * sc * _cos0 / rho)
    lon = _lon0 + math.atan2(x * sc, rho * _cos0 * cc - y * _sin0 * sc)
    return math.degrees(lat), math.degrees(lon)


# ---------------------------------------------------------------- géométrie
def ring_xy(geom):
    return [fwd(p["lat"], p["lon"]) for p in geom]


def shoelace(ring):
    a = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def close_ring(r):
    if len(r) > 2 and (r[0] != r[-1]):
        r = r + [r[0]]
    return r


def stitch(ways):
    """Assemble des segments en anneaux fermés (relations multipolygones)."""
    segs = [list(w) for w in ways if len(w) >= 2]
    rings, used = [], [False] * len(segs)
    for i, s in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        cur = list(s)
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for j, t in enumerate(segs):
                if used[j]:
                    continue
                if t[0] == cur[-1]:
                    cur += t[1:]; used[j] = True; changed = True
                elif t[-1] == cur[-1]:
                    cur += t[-2::-1]; used[j] = True; changed = True
                elif t[-1] == cur[0]:
                    cur = t[:-1] + cur; used[j] = True; changed = True
                elif t[0] == cur[0]:
                    cur = t[::-1][:-1] + cur; used[j] = True; changed = True
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur[:-1])
    return rings


def polygons(el):
    """Retourne (outers, inners) en coordonnées projetées."""
    if el["type"] == "way":
        g = el.get("geometry") or []
        if len(g) < 4:
            return [], []
        pts = [(round(p["lat"], 7), round(p["lon"], 7)) for p in g]
        if pts[0] != pts[-1]:
            return [], []
        return [[fwd(la, lo) for la, lo in pts[:-1]]], []
    outers_ll, inners_ll = [], []
    for m in el.get("members", []):
        g = m.get("geometry")
        if not g:
            continue
        seg = [(round(p["lat"], 7), round(p["lon"], 7)) for p in g]
        (inners_ll if m.get("role") == "inner" else outers_ll).append(seg)
    out = [[fwd(la, lo) for la, lo in r] for r in stitch(outers_ll)]
    inn = [[fwd(la, lo) for la, lo in r] for r in stitch(inners_ll)]
    return out, inn


def net_area(outers, inners):
    return sum(shoelace(r) for r in outers) - sum(shoelace(r) for r in inners)


# ------------------------------------------------------------ rasterisation
def scan_samples(outers, inners, step):
    """Points intérieurs sur une grille régulière (balayage par lignes)."""
    if not outers:
        return []
    ys = [p[1] for r in outers for p in r]
    ymin, ymax = min(ys), max(ys)
    rings = [(r, 1) for r in outers] + [(r, -1) for r in inners]
    pts = []
    y = math.floor(ymin / step) * step + step / 2.0
    while y <= ymax:
        xs = []
        for ring, _ in rings:
            n = len(ring)
            for i in range(n):
                x1, y1 = ring[i]
                x2, y2 = ring[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        if xs:
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x = math.floor(xs[i] / step) * step + step / 2.0
                while x < xs[i + 1]:
                    if x >= xs[i]:
                        pts.append((x, y))
                    x += step
        y += step
    return pts


def centroid(outers):
    pts = [p for r in outers for p in r]
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


# ---------------------------------------------------------------- grille hex
SQ3 = math.sqrt(3.0)


def hex_of(x, y, size=HEX_R):
    q = (SQ3 / 3.0 * x - y / 3.0) / size
    r = (2.0 / 3.0 * y) / size
    # arrondi cube
    cx, cz = q, r
    cy = -cx - cz
    rx, ry, rz = round(cx), round(cy), round(cz)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return int(rx), int(rz)


def hex_center(q, r, size=HEX_R):
    return size * SQ3 * (q + r / 2.0), size * 1.5 * r


HEX_AREA = 1.5 * SQ3 * HEX_R * HEX_R


# ------------------------------------------------------------------ capacité
ACCESS_PUBLIC = {"yes", "permissive", "destination", "unknown", ""}
ACCESS_CLIENT = {"customers"}


def access_class(tags):
    a = (tags.get("access") or "").lower()
    if a in ACCESS_CLIENT:
        return "clients"
    if a in ACCESS_PUBLIC:
        return "public"
    return "prive"


def parse_capacity(v):
    if v is None:
        return None
    v = v.strip()
    if v.isdigit():
        n = int(v)
        return n if 0 < n < 20000 else None
    if ";" in v:                       # « 26;19;63 » : plusieurs sections
        parts = [p.strip() for p in v.split(";")]
        if all(p.isdigit() for p in parts):
            return sum(int(p) for p in parts)
    if "-" in v:                       # « 70-80 » : fourchette
        parts = [p.strip() for p in v.split("-")]
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            return (int(parts[0]) + int(parts[1])) // 2
    return None


def levels_of(tags):
    for k in ("parking:levels", "levels", "building:levels"):
        v = tags.get(k)
        if v and v.strip().isdigit():
            n = int(v)
            if 1 <= n <= 20:
                return n
    return None



# ------------------------------------------------------------ administratif
ZONES = {
    "Agglomération de Montréal": "Montréal",
    "Laval": "Laval",
    "Agglomération de Longueuil": "Longueuil",
}


def admin_polygons(el):
    """Anneaux extérieurs/intérieurs projetés d'une relation limite."""
    outers_ll, inners_ll = [], []
    for m in el.get("members", []):
        g = m.get("geometry")
        if not g or m.get("type") != "way":
            continue
        seg = [(round(p["lat"], 7), round(p["lon"], 7)) for p in g]
        (inners_ll if m.get("role") == "inner" else outers_ll).append(seg)
    out = [[fwd(la, lo) for la, lo in r] for r in stitch(outers_ll) if len(r) >= 3]
    inn = [[fwd(la, lo) for la, lo in r] for r in stitch(inners_ll) if len(r) >= 3]
    return out, inn


def bbox_of(rings):
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    return min(xs), min(ys), max(xs), max(ys)


def in_ring(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y):
            xint = xi + (y - yi) * (xj - xi) / (yj - yi)
            if x < xint:
                inside = not inside
        j = i
    return inside


class Territoire:
    def __init__(self, name, level, outers, inners):
        self.name, self.level = name, level
        self.outers, self.inners = outers, inners
        self.bbox = bbox_of(outers)
        self.area = sum(shoelace(r) for r in outers) - sum(shoelace(r) for r in inners)

    def contains(self, x, y):
        x0, y0, x1, y1 = self.bbox
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        if not any(in_ring(x, y, r) for r in self.outers):
            return False
        return not any(in_ring(x, y, r) for r in self.inners)


def load_admin(path):
    els = json.load(open(path))["elements"]
    out = collections.defaultdict(list)
    for el in els:
        t = el.get("tags", {})
        lvl = t.get("admin_level")
        name = t.get("name")
        if not name or lvl not in ("6", "8", "10"):
            continue
        o, i = admin_polygons(el)
        if not o:
            continue
        out[lvl].append(Territoire(name, lvl, o, i))
    return out



# --------------------------------------------------------- superficie terrestre
LAND_STEP = 50.0   # pas de la grille utilisée pour mesurer la superficie


def grid_key(x, y, step=LAND_STEP):
    return (int(math.floor(x / step)), int(math.floor(y / step)))


def water_grid(path):
    """Ensemble des cellules de 50 m dont le centre tombe dans un plan d'eau."""
    els = json.load(open(path))["elements"]
    occupied = set()
    for el in els:
        if el["type"] == "way":
            o, i = polygons(el)
        else:
            o, i = admin_polygons(el)
        if not o:
            continue
        for x, y in scan_samples(o, i, LAND_STEP):
            occupied.add(grid_key(x, y))
    return occupied


def land_area(terr, water):
    """Superficie terrestre d'un territoire, eau retranchée (grille 50 m)."""
    pts = scan_samples(terr.outers, terr.inners, LAND_STEP)
    if not pts:
        return terr.area, 0.0
    land = sum(1 for x, y in pts if grid_key(x, y) not in water)
    return land * LAND_STEP ** 2, (len(pts) - land) / len(pts)


# ---------------------------------------------------------------------- main
def main(indir, outdir):
    lots = json.load(open(os.path.join(indir, "osm_lots.json")))["elements"]
    spaces = json.load(open(os.path.join(indir, "osm_spaces.json")))["elements"]

    prepared = []
    skipped = 0
    for el in lots:
        tags = el.get("tags", {})
        outers, inners = polygons(el)
        if not outers:
            skipped += 1
            continue
        area = net_area(outers, inners)
        if area < 20:                  # bruit / micro-polygones
            skipped += 1
            continue
        prepared.append({
            "id": f'{el["type"][0]}{el["id"]}',
            "tags": tags,
            "outers": outers,
            "inners": inners,
            "area": area,
            "cap": parse_capacity(tags.get("capacity")),
            "levels": levels_of(tags),
            "kind": tags.get("parking", ""),
            "acc": access_class(tags),
        })
    print(f"{len(prepared)} aires retenues ({skipped} écartées)")

    # ---- calibration m² par place -----------------------------------------
    ratios = []
    for p in prepared:
        if p["cap"] and p["cap"] >= 5 and p["area"] >= 300 and p["kind"] in ("", "surface"):
            lv = p["levels"] or 1
            if lv != 1:
                continue
            r = p["area"] / p["cap"]
            if 8 <= r <= 120:
                ratios.append(r)
    ratio = statistics.median(ratios)
    print(f"calibration : {len(ratios)} stationnements avec capacity exploitable")
    print(f"  médiane {ratio:.1f} m²/place — quartiles "
          f"{statistics.quantiles(ratios, n=4)[0]:.1f} / {statistics.quantiles(ratios, n=4)[2]:.1f}")

    # validation : l'estimateur rejoue-t-il les capacités déclarées ?
    val = []
    for p in prepared:
        if p["cap"] and p["cap"] >= 5 and p["area"] >= 300 and p["kind"] in ("", "surface") \
           and (p["levels"] or 1) == 1:
            val.append((p["area"], p["cap"]))
    err = sorted((a / ratio - c) / c for a, c in val)
    val_abs = statistics.median(abs(e) for e in err)
    val_biais = sum(a / ratio for a, c in val) / sum(c for a, c in val) - 1
    val_p25 = sum(1 for e in err if -0.25 <= e <= 0.25) / len(err)
    print(f"validation sur {len(val)} stationnements déclarant leur capacité :")
    print(f"  erreur absolue médiane {val_abs:.1%} · {val_p25:.0%} des cas à ±25 % · "
          f"biais sur le total {val_biais:+.1%}")

    # contre-vérification : cases individuelles (amenity=parking_space)
    sp_pts, sp_area = [], []
    for el in spaces:
        o, i = polygons(el)
        if o:
            a = net_area(o, i)
            if 5 < a < 80:
                sp_area.append(a)
            sp_pts.append(centroid(o))
    print(f"contrôle : {len(sp_area)} cases individuelles cartographiées, "
          f"médiane {statistics.median(sp_area):.1f} m² (case seule, hors allées)")

    # ---- capacité par stationnement ---------------------------------------
    n_tag = n_est = 0
    for p in prepared:
        lv = p["levels"] or (1 if p["kind"] not in ("multi-storey",) else 2)
        if p["cap"]:
            p["places"] = p["cap"]
            p["src"] = "tag"
            n_tag += 1
        else:
            p["places"] = p["area"] * lv / ratio
            p["src"] = "estime"
            n_est += 1
        p["niveaux"] = lv
    print(f"places : {n_tag} d'après capacity, {n_est} estimées d'après l'aire")

    # ---- rasterisation ------------------------------------------------------
    cells = collections.defaultdict(lambda: {
        "places": 0.0, "aire": 0.0, "n": 0,
        "public": 0.0, "clients": 0.0, "prive": 0.0, "estime": 0.0})
    for k, p in enumerate(prepared):
        pts = scan_samples(p["outers"], p["inners"], SAMPLE_STEP)
        if not pts:
            pts = [centroid(p["outers"])]
        w_area = p["area"] / len(pts)
        w_pl = p["places"] / len(pts)
        per = collections.Counter(hex_of(x, y) for x, y in pts)
        for cell, cnt in per.items():
            c = cells[cell]
            c["places"] += w_pl * cnt
            c["aire"] += w_area * cnt
            c[p["acc"]] += w_pl * cnt
            if p["src"] == "estime":
                c["estime"] += w_pl * cnt
        cells[hex_of(*centroid(p["outers"]))]["n"] += 1
        if k % 4000 == 0:
            print(f"  ... {k}/{len(prepared)}")

    # ---- territoires ------------------------------------------------------
    admin = load_admin(os.path.join(indir, "osm_admin.json"))
    zones = [t for t in admin["6"] if t.name in ZONES]
    zones += [t for t in admin["8"] if t.name == "Laval"]
    print("périmètre : " + ", ".join(t.name for t in zones))
    villes = {t.name: t for t in admin["8"]}
    print("mesure des plans d'eau ...")
    water = water_grid(os.path.join(indir, "osm_water.json"))
    print(f"  {len(water)} cellules de {LAND_STEP:.0f} m en eau "
          f"({len(water) * LAND_STEP ** 2 / 1e6:.0f} km²)")
    arrs = admin["10"]

    def situer(x, y):
        z = next((ZONES.get(t.name, t.name) for t in zones if t.contains(x, y)), None)
        if z is None:
            return None, None
        for t in arrs:
            if t.contains(x, y):
                return z, t.name
        for t in admin["8"]:
            if t.contains(x, y):
                return z, t.name
        return z, None

    out = []
    par_terr = collections.defaultdict(lambda: {"places": 0.0, "aire": 0.0, "cells": 0})
    hors = {"places": 0.0, "cells": 0}
    for (q, r), c in sorted(cells.items()):
        if c["places"] < 0.5:
            continue
        x, y = hex_center(q, r)
        zone, terr = situer(x, y)
        if zone is None:
            hors["places"] += c["places"]; hors["cells"] += 1
            continue
        lat, lon = inv(x, y)
        label = terr or zone
        out.append({
            "lat": round(lat, 5), "lon": round(lon, 5),
            "p": round(c["places"], 1),                      # places estimées
            "a": round(c["aire"]),                           # m² de stationnement
            "n": c["n"],                                     # aires centrées ici
            "pu": round(c["public"], 1),
            "cl": round(c["clients"], 1),
            "pr": round(c["prive"], 1),
            "es": round(c["estime"] / c["places"], 2) if c["places"] else 0,
            "z": zone, "t": label,
        })
        k = (zone, label)
        par_terr[k]["places"] += c["places"]
        par_terr[k]["aire"] += c["aire"]
        par_terr[k]["cells"] += 1

    print(f"hors périmètre : {hors['cells']} cellules, {hors['places']/1000:.0f} k places écartées")

    terr_rows = []
    for (zone, label), v in par_terr.items():
        t = next((a for a in arrs if a.name == label), None) or villes.get(label)
        if t is None:
            continue
        terre, part_eau = land_area(t, water)
        sup = terre / 1e6
        terr_rows.append({
            "zone": zone, "territoire": label,
            "places": round(v["places"]),
            "aire_m2": round(v["aire"]),
            "superficie_terrestre_km2": round(sup, 2),
            "part_eau_pct": round(100 * part_eau, 1),
            "part_sol_pct": round(100 * v["aire"] / terre, 2) if terre else None,
            "places_par_km2": round(v["places"] / sup) if sup else None,
            "m2_par_place_local": round(v["aire"] / v["places"], 1) if v["places"] else None,
        })
    terr_rows.sort(key=lambda r: -(r["part_sol_pct"] or 0))

    tot_places = sum(c["p"] for c in out)
    tot_area = sum(c["a"] for c in out)
    meta = {
        "source": "OpenStreetMap (Overpass), extraction " +
                  json.load(open(os.path.join(indir, "osm_lots.json")))["osm3s"]["timestamp_osm_base"][:10],
        "licence": "ODbL — © contributeurs OpenStreetMap",
        "emprise": "Agglomération de Montréal, Laval, agglomération de Longueuil",
        "hex_rayon_m": HEX_R,
        "hex_aire_m2": round(HEX_AREA),
        "hex_aire_ha": round(HEX_AREA / 10000, 2),
        "pas_rasterisation_m": SAMPLE_STEP,
        "m2_par_place": round(ratio, 1),
        "m2_par_place_n": len(ratios),
        "m2_par_place_q1": round(statistics.quantiles(ratios, n=4)[0], 1),
        "m2_par_place_q3": round(statistics.quantiles(ratios, n=4)[2], 1),
        "case_seule_m2_mediane": round(statistics.median(sp_area), 1),
        "n_cases_individuelles": len(sp_area),
        "validation_n": len(val),
        "validation_err_abs_mediane": round(100 * val_abs, 1),
        "validation_part_25pct": round(100 * val_p25),
        "validation_biais_total": round(100 * val_biais, 1),
        "n_stationnements": len(prepared),
        "n_capacity_tag": n_tag,
        "part_places_estimees": round(sum(c["p"] * c["es"] for c in out) / tot_places, 3),
        "total_places": round(tot_places),
        "total_aire_m2": tot_area,
        "cellules": len(out),
    }
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "densite_stationnement_hex.json"), "w") as f:
        json.dump({"meta": meta, "cells": out}, f, separators=(",", ":"))
    with open(os.path.join(outdir, "stationnement_par_territoire.json"), "w") as f:
        json.dump({"meta": meta, "territoires": terr_rows}, f, ensure_ascii=False, indent=1)
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"\n→ {len(out)} cellules, {tot_places/1e3:.0f} k places, {tot_area/1e6:.1f} km² de stationnement")
    print("\nTop 12 territoires (part du sol en stationnement hors rue) :")
    for r in terr_rows[:12]:
        print(f'  {r["part_sol_pct"]:5.2f}%  {r["places"]:>7} places  {r["territoire"]} ({r["zone"]})')


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data/processed/stationnement")

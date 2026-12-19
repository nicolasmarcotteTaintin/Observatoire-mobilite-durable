#!/usr/bin/env python3
"""Données de la page velo-decembre-2026.html : vélo en début de décembre à Montréal.

Tire les comptages Eco-Compteur de la Ville de Montréal (API CKAN, 2019-2026) et la météo
quotidienne d'Environnement Canada (Montréal-Trudeau), puis écrit le JSON à coller dans la page.

Usage : python3 scripts/velo_decembre/build_data.py <dossier_cache> > data.json
Le dossier de cache garde les fichiers tirés (daily.csv, hourly.csv, meteo.csv, names.json);
le vider pour tout retirer quand la Ville publie la suite (puis ajuster END_DAY).
"""
import collections, csv, datetime, io, json, math, os, sys, urllib.request

END_DAY = 13          # dernier jour de décembre 2026 publié par la Ville
YEARS = range(2019, 2027)
PANEL_YEARS = range(2021, 2027)
CKAN = "https://donnees.montreal.ca/api/3/action/datastore_search_sql"
RES = {2026: "8ebe0b09-be67-4deb-84b5-45b73c7a0acf", 2025: "4d4f1e35-ee03-477d-b5f9-1aa20fcac220",
       2024: "d27ba191-1c4d-4600-97d0-cce568732a91", 2023: "7215a1e9-a532-44ac-903f-f505ffc2b48b",
       2022: "678161ad-b9ce-4b9d-8fa6-115cf1257dbb", 2021: "66175c7c-0164-4477-91c4-aa1593273ee1",
       2020: "08fa3b22-ffd3-4dcd-8c46-143750ceff2a", 2019: "6c5e4fad-4bb7-4355-af6f-c8442b5c1ad3"}
NAMES_RES = "866218c3-dac9-4d8f-bad9-eb04f257206d"
METEO_STATION = 51157  # Montréal-Trudeau
# Compteurs avec 13 jours complets du 1er au 13 décembre, chaque année de 2021 à 2026.
# Écartés à la main : 100003041 (Côte-Ste-Catherine, pic aberrant le 13 déc. 2026),
# 100053055 (Ste-Croix, compte ×5 depuis juin 2026), 100007390 (Métro Laurier, erratique).
PANEL = ["100001753", "100003042", "100012217", "100012218", "100017441", "100047030", "100052600",
         "100052603", "100052605", "100053059", "100054073", "300014986", "300014996", "300020816",
         "300020817"]
LABELS = {"100001753": "Notre-Dame", "100003042": "Parc / Duluth", "100012217": "Rachel / Hôtel-de-Ville",
          "100012218": "Boyer / Rosemont", "100017441": "University / Milton", "100047030": "Viger / Saint-Urbain",
          "100052600": "Rachel / Angus", "100052603": "Piste des Carrières",
          "100052605": "Notre-Dame Est / Bellerive", "100053059": "Valois / La Fontaine",
          "100054073": "16e Avenue / Bélanger", "300014986": "REV Saint-Denis / des Carrières (nord)",
          "300014996": "REV Saint-Denis / Rachel (sud)", "300020816": "REV Saint-Denis / Castelnau (sud)",
          "300020817": "REV Saint-Denis / Castelnau (nord)"}


def sql(q):
    req = urllib.request.Request(CKAN, data=json.dumps({"sql": q}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
    return json.load(urllib.request.urlopen(req, timeout=180))["result"]["records"]


def fetch(cache):
    p = lambda f: os.path.join(cache, f)
    if not os.path.exists(p("daily.csv")):
        with open(p("daily.csv"), "w") as fh:
            w = csv.writer(fh); w.writerow(["date", "id", "n", "rows"])
            for y in YEARS:
                for a, b in (("01-01", "04-01"), ("04-01", "07-01"), ("07-01", "10-01"), ("10-01", "12-32")):
                    for x in sql(f"SELECT date, id_compteur, SUM(nb_passages::int) AS n, COUNT(*) AS c "
                                 f"FROM \"{RES[y]}\" WHERE date >= '{y}-{a}' AND date < '{y}-{b}' "
                                 f"GROUP BY date, id_compteur"):
                        w.writerow([x["date"][:10], x["id_compteur"], x["n"], x["c"]])
    if not os.path.exists(p("hourly.csv")):
        with open(p("hourly.csv"), "w") as fh:
            w = csv.writer(fh); w.writerow(["date", "h", "id", "n"])
            for y in YEARS:
                for x in sql(f"SELECT date, substr(heure,1,2) AS h, id_compteur, SUM(nb_passages::int) AS n "
                             f"FROM \"{RES[y]}\" WHERE date >= '{y}-12-01' AND date <= '{y}-12-{END_DAY:02d}' "
                             f"GROUP BY date, substr(heure,1,2), id_compteur"):
                    w.writerow([x["date"][:10], x["h"], x["id_compteur"], x["n"]])
    if not os.path.exists(p("meteo.csv")):
        with open(p("meteo.csv"), "w") as fh:
            w = csv.writer(fh); w.writerow(["date", "tmean", "tmax", "tmin", "precip", "rain", "snow", "sog"])
            for y in YEARS:
                u = ("https://climate.weather.gc.ca/climate_data/bulk_data_e.html?format=csv"
                     f"&stationID={METEO_STATION}&Year={y}&Month=12&Day=1&timeframe=2&submit=Download+Data")
                raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "curl/8"}), timeout=60)
                for r in csv.DictReader(io.StringIO(raw.read().decode("utf-8-sig"))):
                    w.writerow([r["Date/Time"], r["Mean Temp (°C)"], r["Max Temp (°C)"], r["Min Temp (°C)"],
                                r["Total Precip (mm)"], r["Total Rain (mm)"], r["Total Snow (cm)"], r["Snow on Grnd (cm)"]])


def inv(A):
    n = len(A); M = [list(map(float, r)) + [float(i == j) for j in range(n)] for i, r in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        pv = M[c][c]; M[c] = [x / pv for x in M[c]]
        for r in range(n):
            if r != c:
                f = M[r][c]; M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [r[n:] for r in M]


def model(D, W):
    """Moindres carrés sur log(passages du panel), 15 nov. au 23 déc., 2021-2026 :
    température moyenne, précipitations du jour (plafonnées à 15 mm), neige tombée sur 7 jours,
    fin de semaine, et un effet fixe par année (référence 2021)."""
    X = []; Y = []
    for y in PANEL_YEARS:
        d = datetime.date(y, 11, 15)
        while d <= datetime.date(y, 12, 23):
            k = d.strftime("%m-%d"); w = W.get(d.isoformat())
            if w and w["t"] is not None and w["p"] is not None and all(D[(i, y)].get(k, 0) > 0 for i in PANEL):
                s7 = sum((W.get((d - datetime.timedelta(j)).isoformat(), {}).get("s") or 0) for j in range(7))
                X.append([1.0, w["t"], min(w["p"], 15), s7, float(d.weekday() >= 5)] + [float(y == yy) for yy in range(2022, 2027)])
                Y.append(math.log(sum(D[(i, y)][k] for i in PANEL)))
            d += datetime.timedelta(1)
    k = len(X[0])
    XtX = [[sum(r[a] * r[b] for r in X) for b in range(k)] for a in range(k)]
    Xty = [sum(r[a] * yv for r, yv in zip(X, Y)) for a in range(k)]
    I = inv(XtX); b = [sum(I[a][c] * Xty[c] for c in range(k)) for a in range(k)]
    pred = [sum(x * bb for x, bb in zip(r, b)) for r in X]; ym = sum(Y) / len(Y)
    sse = sum((a - p) ** 2 for a, p in zip(Y, pred))
    s2 = sse / (len(Y) - k)
    eff = {2021: 0.0, **{2022 + j: b[5 + j] for j in range(5)}}
    return {"n": len(Y), "r2": round(1 - sse / sum((a - ym) ** 2 for a in Y), 2),
            "perDegreePct": round(100 * (math.exp(b[1]) - 1), 1), "perMmPct": round(100 * (math.exp(b[2]) - 1), 1),
            "weekendPct": round(100 * (math.exp(b[4]) - 1)),
            "ci2026Pct": round(100 * (math.exp(1.96 * math.sqrt(s2 * I[9][9])) - 1)),
            "vs2026Pct": {y: round(100 * (math.exp(eff[2026] - eff[y]) - 1)) for y in range(2021, 2026)}}


def main(cache):
    fetch(cache)
    D = collections.defaultdict(dict)            # (compteur, année) -> {mm-jj: passages}
    for r in csv.DictReader(open(os.path.join(cache, "daily.csv"))):
        D[(r["id"], int(r["date"][:4]))][r["date"][5:]] = int(r["n"] or 0)
    W = {}
    for r in csv.DictReader(open(os.path.join(cache, "meteo.csv"))):
        f = lambda k: float(r[k]) if r[k] != "" else None
        W[r["date"]] = {"t": f("tmean"), "tx": f("tmax"), "p": f("precip"), "s": f("snow")}
    dec = [f"12-{d:02d}" for d in range(1, END_DAY + 1)]
    n = len(dec)
    valid = lambda i, y, k: D.get((i, y), {}).get(k, 0) > 0
    tot = lambda y, days, ids=PANEL: sum(D[(i, y)].get(k, 0) for i in ids for k in days)

    out = {"endDay": END_DAY, "nCounters": len(PANEL)}

    # 1. Moyenne par jour du panel et météo, 1er au END_DAY décembre
    out["years"] = []
    for y in PANEL_YEARS:
        assert all(valid(i, y, k) for i in PANEL for k in dec), y
        ws = [W[f"{y}-{k}"] for k in dec]
        t = [w["t"] for w in ws if w["t"] is not None]
        out["years"].append({"y": y, "total": tot(y, dec), "perDay": round(tot(y, dec) / n),
                             "t": round(sum(t) / len(t), 1), "snow": round(sum(w["s"] or 0 for w in ws)),
                             "precip": round(sum(w["p"] or 0 for w in ws)), "daysAbove0": sum(1 for x in t if x > 0)})

    # 2. Rétention : moyenne/jour de début décembre en % de la moyenne/jour de septembre (mêmes compteurs)
    out["retention"] = []
    for y in YEARS:
        num = den = k_ = 0
        for i in PANEL:
            d = D.get((i, y), {})
            s = [v for k, v in d.items() if k[:2] == "09" and v > 0]
            if len(s) >= 25 and all(valid(i, y, k) for k in dec):
                num += sum(d[k] for k in dec) / n; den += sum(s) / len(s); k_ += 1
        out["retention"].append({"y": y, "pct": round(100 * num / den, 1), "sept": round(den), "dec": round(num), "n": k_})

    # 3. Journées de décembre où tout le panel est valide (2021-2026)
    out["days"] = []
    for y in PANEL_YEARS:
        for dd in range(1, 32):
            k = f"12-{dd:02d}"; w = W.get(f"{y}-{k}")
            if w and w["t"] is not None and all(valid(i, y, k) for i in PANEL):
                out["days"].append({"d": f"{y}-{k}", "n": tot(y, [k]), "t": w["t"], "tx": w["tx"], "p": w["p"] or 0,
                                    "s": w["s"] or 0, "we": datetime.date(y, 12, dd).weekday() >= 5})

    # 4. Par compteur : 2026 contre le meilleur début de décembre de 2021 à 2025
    out["counters"] = []
    for i in PANEL:
        prev = max((sum(D[(i, y)][k] for k in dec) / n, y) for y in range(2021, 2026))
        s = [v for k, v in D[(i, 2026)].items() if k[:2] == "09" and v > 0]
        out["counters"].append({"name": LABELS[i], "v": round(sum(D[(i, 2026)][k] for k in dec) / n),
                                "prev": round(prev[0]), "prevYear": prev[1]})
    out["counters"].sort(key=lambda c: -c["v"])

    # 5. Profil horaire des jours de semaine (passages par heure, moyenne par jour de semaine)
    H = collections.defaultdict(int)
    for r in csv.DictReader(open(os.path.join(cache, "hourly.csv"))):
        dt = datetime.date.fromisoformat(r["date"])
        if r["id"] in PANEL and dt.weekday() < 5 and dt.day <= END_DAY:
            H[(dt.year, int(r["h"]))] += int(r["n"] or 0)
    out["hourly"] = []
    for y in (2024, 2025, 2026):
        wd = sum(1 for d in range(1, END_DAY + 1) if datetime.date(y, 12, d).weekday() < 5)
        out["hourly"].append({"y": y, "h": [round(H[(y, h)] / wd) for h in range(24)]})

    out["model"] = model(D, W)

    json.dump(out, sys.stdout, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1])

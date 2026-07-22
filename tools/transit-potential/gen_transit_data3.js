// Génère data/transit-potential.js (version CMM) :
// 102 unités (80 municipalités CMM + 19 arr. Montréal + 3 arr. Longueuil),
// géométrie OSM simplifiée projetée en viewBox + indicateurs réels :
//  - population : MAMH (répertoire des municipalités) / Recensement 2021 (arr.)
//  - revenu médian des ménages 2020 : Recensement 2021 (id 243) par municipalité
//  - véhicules AU (autos + camions légers) : SAAQ 2022 par code géographique
//  - desserte : arrêts bus / métro / REM / gares (OSM, stops2/)
const fs = require("fs");
const path = require("path");

const units = JSON.parse(fs.readFileSync(path.join(__dirname, "cmm_units.json"), "utf8"));

// --- arrêts (stops2/s<relid>.json : bus, métro, REM, gares) ---
const stops = {};
for (const f of fs.readdirSync(path.join(__dirname, "stops2")).filter((x) => /^s\d+\.json$/.test(x))) {
  const d = JSON.parse(fs.readFileSync(path.join(__dirname, "stops2", f), "utf8"));
  const c = d.elements.map((e) => Number(e.tags.total || 0));
  stops[Number(f.slice(1, -5))] = { bus: c[0] || 0, metro: c[1] || 0, rem: c[2] || 0, train: c[3] || 0 };
}

// --- Navette en auto (Recensement 2021, id 2603 total / 2604 auto) ---
// Municipalités : taux C10 du profil des CSD. Arrondissements : agrégation des
// secteurs de recensement (comptes C1) affectés via ct_assign.json.
const TAIL = /,(260[34]),"[^"]*",([^,]*),(\d*),"[^"]*",\d*,"[^"]*",\d*,"[^"]*",([0-9.]*)/;
const csdAuto = {};
{
  const acc = {};
  for (const line of fs.readFileSync(path.join(__dirname, "csd_commute.txt"), "latin1").trim().split("\n")) {
    const g = line.match(/^2021,"[^"]*","24(\d{5})","Census subdivision"/);
    const t = line.match(TAIL);
    if (!g || !t) continue;
    (acc[g[1]] = acc[g[1]] || {})[t[1]] = { c1: Number(t[3]), rate: Number(t[4]) };
  }
  for (const [cg, v] of Object.entries(acc)) {
    if (v["2604"] && Number.isFinite(v["2604"].rate) && v["2604"].rate > 0) csdAuto[cg] = v["2604"].rate;
  }
}
const ctAssign = JSON.parse(fs.readFileSync(path.join(__dirname, "ct_assign.json"), "utf8"));
const arrAuto = {};
{
  const acc = {}; // slug -> {total, car}
  for (const line of fs.readFileSync(path.join(__dirname, "ct_commute.txt"), "latin1").trim().split("\n")) {
    const g = line.match(/^2021,"[^"]*","([0-9.]+)","Census tract"/);
    const t = line.match(TAIL);
    if (!g || !t) continue;
    const slug = ctAssign[g[1]];
    if (!slug) continue;
    const a = (acc[slug] = acc[slug] || { total: 0, car: 0 });
    if (t[1] === "2603") a.total += Number(t[3]) || 0;
    else a.car += Number(t[3]) || 0;
  }
  for (const [slug, v] of Object.entries(acc)) {
    if (v.total > 0) arrAuto[slug] = Math.round((1000 * v.car) / v.total) / 10;
  }
  console.log("navette arrondissements:", Object.keys(arrAuto).length);
}
console.log("navette municipalités:", Object.keys(csdAuto).length);

// --- Recensement : revenu médian des ménages (2020) par CSD (ALT_GEO_CODE=24+mcode) ---
const income = {};
for (const line of fs.readFileSync(path.join(__dirname, "census_income_csd.txt"), "latin1").trim().split("\n")) {
  const m = line.match(/^2021,"[^"]*","24(\d{5})","Census subdivision",/);
  if (!m) continue;
  // GEO_NAME et CHARACTERISTIC_NAME contiennent des virgules : on ancre la valeur
  // C1_COUNT_TOTAL sur le libellé (…, CHARACTERISTIC_NOTE vide, valeur).
  const v = line.match(/Median total income of household in 2020 \(\$\)",[^,]*,([0-9]+)/);
  if (v) income[m[1]] = Number(v[1]);
}
console.log("revenus CSD:", Object.keys(income).length);

// --- Arrondissements : population (Recensement 2021) et revenu médian (profils publiés,
//     ordres de grandeur à valider) ; véhicules : estimations publiées (Montréal),
//     taux municipal SAAQ appliqué (Longueuil). ---
const ARR = {
  "ville-marie": { population: 103017, revenuMedian: 58000 },
  "le-plateau-mont-royal": { population: 110329, revenuMedian: 62000 },
  "lachine": { population: 46971, revenuMedian: 61000 },
  "riviere-des-prairies-pointe-aux-trembles": { population: 114434, revenuMedian: 68000 },
  "anjou": { population: 45288, revenuMedian: 58000 },
  "mercier-hochelaga-maisonneuve": { population: 145589, revenuMedian: 55500 },
  "montreal-nord": { population: 86857, revenuMedian: 48000 },
  "ahuntsic-cartierville": { population: 134245, revenuMedian: 60500 },
  "villeray-saint-michel-parc-extension": { population: 144814, revenuMedian: 49500 },
  "saint-leonard": { population: 80983, revenuMedian: 54000 },
  "rosemont-la-petite-patrie": { population: 146501, revenuMedian: 59500 },
  "outremont": { population: 26505, revenuMedian: 93000 },
  "lasalle": { population: 82933, revenuMedian: 59000 },
  "verdun": { population: 72820, revenuMedian: 63000 },
  "le-sud-ouest": { population: 84930, revenuMedian: 64000 },
  "saint-laurent": { population: 104366, revenuMedian: 65000 },
  "cote-des-neiges-notre-dame-de-grace": { population: 173729, revenuMedian: 55000 },
  "pierrefonds-roxboro": { population: 73194, revenuMedian: 78000 },
  "l-ile-bizard-sainte-genevieve": { population: 18948, revenuMedian: 92000 },
  // Longueuil (arrondissements) — population Recensement 2021 ; revenu : profils publiés.
  "le-vieux-longueuil": { population: 140103, revenuMedian: 62000 },
  "saint-hubert": { population: 84354, revenuMedian: 70000 },
  "greenfield-park": { population: 17337, revenuMedian: 64000 },
};

// --- fusion ---
const rows = units.map((u) => {
  const st = stops[u.osmId];
  if (!st) throw new Error("arrêts manquants: " + u.name + " (" + u.osmId + ")");
  let population, revenuMedian, autoPct;
  let approx = false;
  if (u.type === "arrondissement") {
    const a = ARR[u.slug];
    if (!a) throw new Error("données arr. manquantes: " + u.slug);
    population = a.population;
    revenuMedian = a.revenuMedian;
    autoPct = arrAuto[u.slug] ?? null;
    approx = true; // revenu : profil publié, pas de donnée ouverte par arrondissement
  } else {
    population = u.population;
    revenuMedian = income[u.mcode] ?? null;
    autoPct = csdAuto[u.mcode] ?? null;
  }
  return {
    slug: u.slug,
    name: u.name,
    type: u.type,
    parent: u.parent,
    areaKm2: u.areaKm2,
    population,
    revenuMedian,
    autoPct,
    approx,
    arretsBus: st.bus,
    stationsMetro: st.metro,
    stationsRem: st.rem,
    garesTrain: st.train,
    rings: u.rings,
  };
});

// unités sans revenu (petites municipalités supprimées du recensement) : signaler
rows.filter((r) => r.revenuMedian === null).forEach((r) => console.log("  sans revenu:", r.name));
rows.filter((r) => r.autoPct === null).forEach((r) => console.log("  sans navette:", r.name));

// --- projection viewBox ---
const W = 960;
const H = 660;
const PAD = 14;
const latMid = 45.5;
const kx = Math.cos((latMid * Math.PI) / 180);
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
for (const r of rows) for (const ring of r.rings) for (const [lon, lat] of ring) {
  const x = lon * kx, y = -lat;
  if (x < minX) minX = x; if (x > maxX) maxX = x;
  if (y < minY) minY = y; if (y > maxY) maxY = y;
}
const scale = Math.min((W - 2 * PAD) / (maxX - minX), (H - 2 * PAD) / (maxY - minY));
rows.forEach((r) => {
  r.rings = r.rings.map((ring) =>
    ring.map(([lon, lat]) => [
      Math.round(((lon * kx - minX) * scale + PAD) * 10) / 10,
      Math.round(((-lat - minY) * scale + PAD) * 10) / 10,
    ]),
  );
});

rows.sort((a, b) => a.name.localeCompare(b.name, "fr"));

const js = `// Potentiel non réalisé de transport en commun — Communauté métropolitaine de
// Montréal (82 municipalités; Montréal et Longueuil détaillées par arrondissement).
// Géométrie : OpenStreetMap (ODbL, juillet 2026), simplifiée (~60 m).
// Desserte : arrêts de bus, stations de métro, stations du REM et gares (OSM).
// Population : MAMH (répertoire des municipalités) et Recensement 2021 (arrondissements).
// Revenu médian des ménages 2020 : Recensement 2021 (profil des CSD); arrondissements :
// ordres de grandeur publiés (approx). Navette en auto : Recensement 2021 (CSD; arrondissements par agrégation des secteurs de recensement).
window.OBS_TRANSIT_POTENTIEL = ${JSON.stringify({ updated: "2026-07", view: { width: W, height: H }, arrondissements: rows })};
`;
fs.writeFileSync(path.join(__dirname, "transit-potential.js"), js);
console.log("unités:", rows.length, "| taille:", Math.round(js.length / 1024), "Ko");

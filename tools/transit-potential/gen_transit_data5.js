// Génère data/transit-potential.js (carte mono-variable « navette en auto ») :
//  - secteurs : 1004 secteurs de recensement de la RMR de Montréal (limites
//    StatCan reprojetées/simplifiées) avec leur taux réel de navette en auto
//    (Recensement 2021, id 2604, taux C10) — granularité la plus fine publiée ;
//  - unites : les 102 unités CMM (municipalités/arrondissements) comme couche
//    de repérage et de secours (zones CMM hors RMR sans secteurs).
const fs = require("fs");
const path = require("path");

const units = JSON.parse(fs.readFileSync(path.join(__dirname, "cmm_units.json"), "utf8"));

// Emprise demandée : Laval au nord, Longueuil au sud — on garde Laval,
// l'île de Montréal (arrondissements et villes liées) et Longueuil.
const ISLAND_MUNIS = new Set([
  "Westmount", "Côte-Saint-Luc", "Hampstead", "Montréal-Ouest", "Mont-Royal",
  "Montréal-Est", "Dorval", "L'Île-Dorval", "Pointe-Claire", "Kirkland",
  "Beaconsfield", "Baie-D'Urfé", "Sainte-Anne-de-Bellevue", "Senneville",
  "Dollard-des-Ormeaux", "Laval", "Brossard", "Saint-Lambert",
]);
const keepUnit = (u) => u.type === "arrondissement" || ISLAND_MUNIS.has(u.name);

const tracts = JSON.parse(fs.readFileSync(path.join(__dirname, "mtl_tracts.json"), "utf8"));
const ctCsd = JSON.parse(fs.readFileSync(path.join(__dirname, "ct_csd.json"), "utf8"));
const ctAssign = JSON.parse(fs.readFileSync(path.join(__dirname, "ct_assign.json"), "utf8"));
const metro = JSON.parse(fs.readFileSync(path.join(__dirname, "metro.json"), "utf8"));

// --- taux de navette en auto ---
const TAIL = /,(260[34]),"[^"]*",([^,]*),(\d*),"[^"]*",\d*,"[^"]*",\d*,"[^"]*",([0-9.]*)/;

// par secteur (taux C10 direct)
const ctRate = {};
for (const line of fs.readFileSync(path.join(__dirname, "ct_commute.txt"), "latin1").trim().split("\n")) {
  const g = line.match(/^2021,"[^"]*","([0-9.]+)","Census tract"/);
  const t = line.match(TAIL);
  if (!g || !t || t[1] !== "2604") continue;
  const rate = Number(t[4]);
  if (Number.isFinite(rate) && t[4] !== "") ctRate[g[1]] = rate;
}
console.log("secteurs avec taux:", Object.keys(ctRate).length, "/", tracts.length);

// par municipalité (CSD)
const csdAuto = {};
for (const line of fs.readFileSync(path.join(__dirname, "csd_commute.txt"), "latin1").trim().split("\n")) {
  const g = line.match(/^2021,"[^"]*","24(\d{5})","Census subdivision"/);
  const t = line.match(TAIL);
  if (!g || !t || t[1] !== "2604") continue;
  const rate = Number(t[4]);
  if (Number.isFinite(rate) && t[4] !== "") csdAuto[g[1]] = rate;
}

// par arrondissement (agrégation des comptes C1 des secteurs affectés)
const arrAuto = {};
{
  const acc = {};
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
}

// population des arrondissements (repérage/palmarès)
const ARR_POP = {
  "ville-marie": 103017, "le-plateau-mont-royal": 110329, "lachine": 46971,
  "riviere-des-prairies-pointe-aux-trembles": 114434, "anjou": 45288,
  "mercier-hochelaga-maisonneuve": 145589, "montreal-nord": 86857,
  "ahuntsic-cartierville": 134245, "villeray-saint-michel-parc-extension": 144814,
  "saint-leonard": 80983, "rosemont-la-petite-patrie": 146501, "outremont": 26505,
  "lasalle": 82933, "verdun": 72820, "le-sud-ouest": 84930, "saint-laurent": 104366,
  "cote-des-neiges-notre-dame-de-grace": 173729, "pierrefonds-roxboro": 73194,
  "l-ile-bizard-sainte-genevieve": 18948, "le-vieux-longueuil": 140103,
  "saint-hubert": 84354, "greenfield-park": 17337,
};

// noms d'affichage des secteurs : arrondissement si affecté, sinon municipalité
const slugName = Object.fromEntries(units.map((u) => [u.slug, u.name]));

// --- CSD couverts par des secteurs (pour la couche de secours) ---
const coveredCsd = new Set(Object.values(ctCsd).map((x) => x.csd));

// --- fusion unités ---
const unitRows = units.filter(keepUnit).map((u) => {
  const population = u.type === "arrondissement" ? ARR_POP[u.slug] : u.population;
  const autoPct = u.type === "arrondissement" ? (arrAuto[u.slug] ?? null) : (csdAuto[u.mcode] ?? null);
  const hasTracts = u.type === "arrondissement" || coveredCsd.has("24" + u.mcode);
  return { slug: u.slug, name: u.name, type: u.type, parent: u.parent, population, autoPct, hasTracts, rings: u.rings };
});
console.log("unités CMM sans secteurs (secours):", unitRows.filter((r) => !r.hasTracts).map((r) => r.name).join(", ") || "aucune");

// --- couche secteurs ---
const keptCsd = new Set(
  units.filter(keepUnit).map((u) => "24" + u.mcode),
);
// Sections rurales de Saint-Hubert (Longueuil) débordant au sud : écartées.
const tractCentroidLat = (t) => {
  let s = 0, n = 0;
  for (const r of t.rings) for (const [, lat] of r) { s += lat; n++; }
  return s / n;
};
const tractRows = tracts
  .filter((t) => ctCsd[t.id] && keptCsd.has(ctCsd[t.id].csd))
  .filter((t) => !(ctCsd[t.id].csd === "2458227" && tractCentroidLat(t) < 45.475))
  .map((t) => {
  const slug = ctAssign[t.id];
  const label = slug ? slugName[slug] : (ctCsd[t.id] ? ctCsd[t.id].name.replace(/�/g, "é") : "");
  return { id: t.id, label, autoPct: ctRate[t.id] ?? null, rings: t.rings };
});

// --- projection commune (emprise = CMM ∪ RMR) ---
const W = 960, H = 660, PAD = 14;
const kx = Math.cos(45.5 * Math.PI / 180);
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
const scan = (rings) => {
  for (const ring of rings) for (const [lon, lat] of ring) {
    const x = lon * kx, y = -lat;
    if (x < minX) minX = x; if (x > maxX) maxX = x;
    if (y < minY) minY = y; if (y > maxY) maxY = y;
  }
};
tractRows.forEach((r) => scan(r.rings));
const scale = Math.min((W - 2 * PAD) / (maxX - minX), (H - 2 * PAD) / (maxY - minY));
const project = (rings) =>
  rings.map((ring) =>
    ring.map(([lon, lat]) => [
      Math.round(((lon * kx - minX) * scale + PAD) * 10) / 10,
      Math.round(((-lat - minY) * scale + PAD) * 10) / 10,
    ]),
  );
unitRows.forEach((r) => (r.rings = project(r.rings)));
tractRows.forEach((r) => (r.rings = project(r.rings)));

// --- métro : lignes (couleurs officielles OSM) + stations proches d'une ligne ---
const metroLines = metro.lines.map((l) => ({
  ref: l.ref,
  name: l.name,
  colour: l.colour,
  segs: l.segs.map((seg) => seg.map(([lon, lat]) => project([[[lon, lat]]])[0][0])),
}));
const nearLine = (lon, lat) => {
  const mx = 111320 * Math.cos(45.5 * Math.PI / 180), my = 110540;
  for (const l of metro.lines) for (const seg of l.segs) for (let i = 0; i < seg.length - 1; i++) {
    const ax = seg[i][0] * mx, ay = seg[i][1] * my;
    const bx = seg[i + 1][0] * mx, by = seg[i + 1][1] * my;
    const px = lon * mx, py = lat * my;
    const dx = bx - ax, dy = by - ay;
    const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
    if (Math.hypot(px - (ax + t * dx), py - (ay + t * dy)) < 250) return true;
  }
  return false;
};
const metroStations = metro.stations
  .filter((s) => nearLine(s.lon, s.lat))
  .map((s) => {
    const [[pt]] = project([[[s.lon, s.lat]]]);
    return { name: s.name, x: pt[0], y: pt[1] };
  });
// gares : seulement celles situées dans une unité affichée (point-dans-polygone)
const inRing = (pt, ring) => {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]; const [xj, yj] = ring[j];
    if (yi > pt[1] !== yj > pt[1] && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const keptUnitsRaw = units.filter(keepUnit);
const gares = (metro.gares || [])
  .filter((g) => keptUnitsRaw.some((u) => u.rings.some((ring) => inRing([g.lon, g.lat], ring))))
  .map((g) => {
    const [[pt]] = project([[[g.lon, g.lat]]]);
    return { name: g.name, x: pt[0], y: pt[1] };
  });
console.log("métro:", metroLines.length, "lignes,", metroStations.length, "stations |", "gares dans le cadre:", gares.length);

unitRows.sort((a, b) => a.name.localeCompare(b.name, "fr"));

const payload = {
  updated: "2026-07",
  view: { width: W, height: H },
  unites: unitRows,
  secteurs: tractRows,
  metro: { lines: metroLines, stations: metroStations, gares },
};
const js = `// Navette en auto — part des travailleurs se déplaçant en auto, camion ou
// fourgonnette (Recensement 2021, caractéristique 2604). Granularité : secteurs
// de recensement de la RMR de Montréal (limites StatCan simplifiées ~35 m);
// Emprise : Laval, île de Montréal et Longueuil; limites municipales (OSM) en repérage.
window.OBS_TRANSIT_POTENTIEL = ${JSON.stringify(payload)};
`;
fs.writeFileSync(path.join(__dirname, "transit-potential.js"), js);
console.log("secteurs:", tractRows.length, "| unités:", unitRows.length, "| taille:", Math.round(js.length / 1024), "Ko");

// Carte « navette en auto » — ville de Québec (et Lévis), par secteur de
// recensement (RMR 421). Unités de repérage : 6 arrondissements de Québec,
// 3 de Lévis, L'Ancienne-Lorette, Saint-Augustin-de-Desmaures, Wendake.
// Écrit transit-potential-quebec.js (window.OBS_TRANSIT_POTENTIEL_QC).
const fs = require("fs");
const path = require("path");

const KEPT_CSD = new Set(["2423027", "2423057", "2423072", "2423802", "2425213"]);

// --- outils géométrie (mêmes algos que le pipeline Montréal) ---
function stitchRings(members) {
  const ways = members
    .filter((m) => m.type === "way" && (m.role === "outer" || m.role === ""))
    .map((m) => m.geometry.map((p) => [p.lon, p.lat]));
  const rings = [];
  const used = new Array(ways.length).fill(false);
  const key = (pt) => pt[0].toFixed(7) + "," + pt[1].toFixed(7);
  for (let i = 0; i < ways.length; i++) {
    if (used[i]) continue;
    used[i] = true;
    let ring = ways[i].slice();
    let closed = key(ring[0]) === key(ring[ring.length - 1]);
    while (!closed) {
      let ext = false;
      for (let j = 0; j < ways.length; j++) {
        if (used[j]) continue;
        const w = ways[j];
        const endR = key(ring[ring.length - 1]);
        if (key(w[0]) === endR) { ring = ring.concat(w.slice(1)); used[j] = true; ext = true; }
        else if (key(w[w.length - 1]) === endR) { ring = ring.concat(w.slice(0, -1).reverse()); used[j] = true; ext = true; }
        if (ext) break;
      }
      if (!ext) break;
      closed = key(ring[0]) === key(ring[ring.length - 1]);
    }
    if (ring.length > 3) rings.push(ring);
  }
  return rings;
}
function simplify(points, tolM) {
  if (points.length < 3) return points;
  const lat0 = points[0][1];
  const mx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const my = 110540;
  const proj = points.map(([lon, lat]) => [lon * mx, lat * my]);
  const keep = new Array(points.length).fill(false);
  keep[0] = keep[points.length - 1] = true;
  const stack = [[0, points.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let maxD = 0, idx = -1;
    const [ax, ay] = proj[a]; const [bx, by] = proj[b];
    const dx = bx - ax, dy = by - ay; const len2 = dx * dx + dy * dy || 1;
    for (let i = a + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((proj[i][0] - ax) * dx + (proj[i][1] - ay) * dy) / len2));
      const d = Math.hypot(proj[i][0] - (ax + t * dx), proj[i][1] - (ay + t * dy));
      if (d > maxD) { maxD = d; idx = i; }
    }
    if (maxD > tolM && idx > 0) { keep[idx] = true; stack.push([a, idx], [idx, b]); }
  }
  return points.filter((_, i) => keep[i]);
}
const inRing = (pt, ring) => {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]; const [xj, yj] = ring[j];
    if (yi > pt[1] !== yj > pt[1] && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};

// --- unités (12) ---
const unitsRaw = JSON.parse(fs.readFileSync(path.join(__dirname, "qc_units_raw.json"), "utf8")).elements;
const units = unitsRaw.map((rel) => ({
  name: rel.tags.name,
  rings: stitchRings(rel.members).map((r) => simplify(r, 60)).filter((r) => r.length > 3),
}));
console.log("unités:", units.map((u) => u.name).join(" | "));

// --- affectation CT -> unité (vote majoritaire des AD de Québec/Lévis) ---
const votes = {};
for (const line of fs.readFileSync(path.join(__dirname, "qc_das.txt"), "utf8").trim().split("\n")) {
  const [, ct, lat, lon] = line.split(" ");
  const pt = [Number(lon), Number(lat)];
  const unit = units.find((u) => u.rings.some((ring) => inRing(pt, ring)));
  if (!unit) continue;
  (votes[ct] = votes[ct] || {})[unit.name] = (votes[ct][unit.name] || 0) + 1;
}
const ctUnit = {};
for (const [ct, v] of Object.entries(votes)) {
  ctUnit[ct] = Object.entries(v).sort((a, b) => b[1] - a[1])[0][0];
}
console.log("CT affectés à un arrondissement:", Object.keys(ctUnit).length);

// --- secteurs + taux ---
const ctCsd = JSON.parse(fs.readFileSync(path.join(__dirname, "ct_csd_qc.json"), "utf8"));
const tracts = JSON.parse(fs.readFileSync(path.join(__dirname, "qc_tracts.json"), "utf8"));
const TAIL = /,(260[34]),"[^"]*",([^,]*),(\d*),"[^"]*",\d*,"[^"]*",\d*,"[^"]*",([0-9.]*)/;
const ctRate = {};
for (const line of fs.readFileSync(path.join(__dirname, "ct_commute_qc.txt"), "latin1").trim().split("\n")) {
  const g = line.match(/^2021,"[^"]*","([0-9.]+)","Census tract"/);
  const t = line.match(TAIL);
  if (!g || !t || t[1] !== "2604") continue;
  if (t[4] !== "" && Number.isFinite(Number(t[4]))) ctRate[g[1]] = Number(t[4]);
}
const fixName = (s) => s.replace(/�/g, "é");
// « couche d'oignon » : on écarte les grands secteurs ruraux périphériques
// (> 15 km²) pour resserrer la carte sur le tissu urbain.
const tractAreaKm2 = (rings) => {
  let s = 0;
  for (const r of rings) {
    const lat0 = r[0][1];
    const mx = 111.32 * Math.cos((lat0 * Math.PI) / 180), my = 110.54;
    let a = 0;
    for (let i = 0; i < r.length - 1; i++) a += r[i][0] * mx * r[i + 1][1] * my - r[i + 1][0] * mx * r[i][1] * my;
    s += Math.abs(a / 2);
  }
  return s;
};
const tractRows = tracts
  .filter((t) => ctCsd[t.id] && KEPT_CSD.has(ctCsd[t.id].csd))
  .filter((t) => tractAreaKm2(t.rings) <= 15)
  .map((t) => ({
    id: t.id,
    label: ctUnit[t.id] || fixName(ctCsd[t.id].name),
    autoPct: ctRate[t.id] ?? null,
    rings: t.rings,
  }));
console.log("secteurs retenus:", tractRows.length, "| avec taux:", tractRows.filter((t) => t.autoPct !== null).length);

// --- projection ---
const W = 960, PAD = 14;
const kx = Math.cos(46.85 * (Math.PI / 180));
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
for (const r of tractRows) for (const ring of r.rings) for (const [lon, lat] of ring) {
  const x = lon * kx, y = -lat;
  if (x < minX) minX = x; if (x > maxX) maxX = x;
  if (y < minY) minY = y; if (y > maxY) maxY = y;
}
const H = Math.round(((maxY - minY) / (maxX - minX)) * (W - 2 * PAD) + 2 * PAD);
const scale = Math.min((W - 2 * PAD) / (maxX - minX), (H - 2 * PAD) / (maxY - minY));
const project = (rings) =>
  rings.map((ring) =>
    ring.map(([lon, lat]) => [
      Math.round(((lon * kx - minX) * scale + PAD) * 10) / 10,
      Math.round(((-lat - minY) * scale + PAD) * 10) / 10,
    ]),
  );
tractRows.forEach((r) => (r.rings = project(r.rings)));
const unitRows = units.map((u) => ({ name: u.name, hasTracts: true, autoPct: null, rings: project(u.rings) }));

// Métrobus (RTC) : lignes superposées, sans stations
const metrobus = JSON.parse(fs.readFileSync(path.join(__dirname, "metrobus.json"), "utf8"));
const metroLines = metrobus.lines.map((l) => ({
  ref: l.ref,
  name: l.name,
  colour: l.colour,
  dashed: false,
  segs: l.segs.map((seg) => seg.map(([lon, lat]) => project([[[lon, lat]]])[0][0])),
}));
console.log("métrobus:", metroLines.length, "lignes");

const payload = { updated: "2026-07", view: { width: W, height: H }, unites: unitRows, secteurs: tractRows, metro: { lines: metroLines, stations: [] } };
const js = `// Navette en auto — ville de Québec et Lévis, par secteur de recensement
// (Recensement 2021, caractéristique 2604; limites StatCan simplifiées ~35 m).
// Repérage : arrondissements de Québec et de Lévis, municipalités enclavées (OSM).
window.OBS_TRANSIT_POTENTIEL_QC = ${JSON.stringify(payload)};
`;
fs.writeFileSync(path.join(__dirname, "transit-potential-quebec.js"), js);
console.log("viewBox:", W, "x", H, "| taille:", Math.round(js.length / 1024), "Ko");

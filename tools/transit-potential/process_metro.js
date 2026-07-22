// Condense les relations OSM du métro : un tracé par ligne (ref), segments =
// géométrie des ways (légèrement simplifiée), stations dédupliquées par nom.
const fs = require("fs");
const d = JSON.parse(fs.readFileSync("metro_raw.json", "utf8"));
const rels = d.elements.filter((e) => e.type === "relation");
const nodes = d.elements.filter((e) => e.type === "node");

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
      const dd = Math.hypot(proj[i][0] - (ax + t * dx), proj[i][1] - (ay + t * dy));
      if (dd > maxD) { maxD = dd; idx = i; }
    }
    if (maxD > tolM && idx > 0) { keep[idx] = true; stack.push([a, idx], [idx, b]); }
  }
  return points.filter((_, i) => keep[i]);
}

const byRef = {};
for (const rel of rels) {
  if (byRef[rel.tags.ref]) continue; // une direction suffit (même tracé)
  const segs = rel.members
    .filter((m) => m.type === "way" && m.geometry && m.role !== "platform")
    .map((m) => simplify(m.geometry.map((p) => [p.lon, p.lat]), 12));
  byRef[rel.tags.ref] = { ref: rel.tags.ref, name: rel.tags.name.replace(/ vers .*$/, ""), colour: rel.tags.colour, segs };
}
const stations = [];
const seen = new Set();
for (const n of nodes) {
  const name = (n.tags && n.tags.name) || "";
  if (!name || seen.has(name)) continue;
  seen.add(name);
  stations.push({ name, lon: n.lon, lat: n.lat });
}
// Prolongement de la ligne bleue (en chantier) : tracé pointillé
const bleu = JSON.parse(fs.readFileSync("bleue_raw.json", "utf8")).elements
  .filter((w) => /Ligne Bleue \(prolongement\)/i.test(w.tags.name || ""))
  .map((w) => simplify(w.geometry.map((p) => [p.lon, p.lat]), 12));
byRef["5p"] = { ref: "5p", name: "Prolongement de la ligne bleue (en chantier)", colour: "#3465B4", dashed: true, segs: bleu };
console.log("prolongement bleu:", bleu.length, "segments");

// Gares de train (exo / VIA), hors REM (station=light_rail)
const garesRaw = JSON.parse(fs.readFileSync("gares_raw.json", "utf8")).elements;
const gares = [];
const seenG = new Set();
for (const n of garesRaw) {
  const t = n.tags || {};
  if (t.station === "light_rail") continue;
  const name = (t.name || "").replace(/^Gare (de |centrale de )?/i, "");
  if (!name || seenG.has(name)) continue;
  seenG.add(name);
  gares.push({ name, lon: n.lon, lat: n.lat });
}
fs.writeFileSync("metro.json", JSON.stringify({ lines: Object.values(byRef), stations, gares }));
console.log("gares (exo/VIA):", gares.length);
console.log("lignes:", Object.keys(byRef).join(","), "| stations uniques:", stations.length,
  "| points:", Object.values(byRef).reduce((s, l) => s + l.segs.reduce((x, r) => x + r.length, 0), 0));

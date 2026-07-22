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
// Prolongement de la ligne bleue (en chantier) : tracé pointillé.
// On ne garde que la composante connexe la plus longue (écarte les bretelles
// de garage isolées) et on raccorde l'extrémité ouest à la station Saint-Michel.
const distM = (a, b) => {
  const mx = 111320 * Math.cos(((a[1] + b[1]) / 2) * Math.PI / 180);
  return Math.hypot((a[0] - b[0]) * mx, (a[1] - b[1]) * 110540);
};
const segLen = (seg) => seg.slice(1).reduce((s, p, i) => s + distM(seg[i], p), 0);
{
  const raw = JSON.parse(fs.readFileSync("bleue_raw.json", "utf8")).elements
    .filter((w) => /Ligne Bleue \(prolongement\)/i.test(w.tags.name || ""))
    .map((w) => simplify(w.geometry.map((p) => [p.lon, p.lat]), 12));
  // composantes connexes (extrémités à moins de 60 m)
  const comp = raw.map((_, i) => i);
  const find = (i) => (comp[i] === i ? i : (comp[i] = find(comp[i])));
  const ends = (seg) => [seg[0], seg[seg.length - 1]];
  for (let i = 0; i < raw.length; i++)
    for (let j = i + 1; j < raw.length; j++)
      if (ends(raw[i]).some((a) => ends(raw[j]).some((b) => distM(a, b) < 60)))
        comp[find(i)] = find(j);
  const byComp = {};
  raw.forEach((seg, i) => {
    const c = find(i);
    (byComp[c] = byComp[c] || []).push(seg);
  });
  const main = Object.values(byComp).sort(
    (a, b) => b.reduce((s, x) => s + segLen(x), 0) - a.reduce((s, x) => s + segLen(x), 0),
  )[0];
  // raccord à Saint-Michel : rallonger l'extrémité la plus proche de la station
  const stMichel = stations.find((s) => s.name === "Saint-Michel");
  if (stMichel) {
    const target = [stMichel.lon, stMichel.lat];
    let best = null;
    for (const seg of main) {
      for (const end of [0, seg.length - 1]) {
        const d = distM(seg[end], target);
        if (!best || d < best.d) best = { seg, end, d };
      }
    }
    if (best && best.d > 30 && best.d < 2000) {
      if (best.end === 0) best.seg.unshift(target);
      else best.seg.push(target);
    }
  }
  byRef["5p"] = { ref: "5p", name: "Prolongement de la ligne bleue (en chantier)", colour: "#3465B4", dashed: true, segs: main };
  console.log("prolongement bleu:", main.length, "segments retenus /", raw.length);
}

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

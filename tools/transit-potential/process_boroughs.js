// Assemble les relations OSM par arrondissement (boroughs/b*.json) en polygones,
// simplifie (Douglas-Peucker) et projette en coordonnées SVG compactes.
// Sortie: mtl_boroughs.json  { name, slug, areaKm2, rings:[[x,y]...], bbox }
const fs = require("fs");
const path = require("path");

const DIR = path.join(__dirname, "boroughs");
const TOL_METERS = 45; // tolérance de simplification

const files = fs.readdirSync(DIR).filter((f) => /^b\d+\.json$/.test(f));
const out = [];

const slugify = (s) =>
  s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/['’]/g, "-")
    .replace(/[–—]/g, "-")
    .replace(/[^a-zA-Z0-9-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .toLowerCase();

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
      let extended = false;
      for (let j = 0; j < ways.length; j++) {
        if (used[j]) continue;
        const w = ways[j];
        const endR = key(ring[ring.length - 1]);
        if (key(w[0]) === endR) {
          ring = ring.concat(w.slice(1));
          used[j] = true;
          extended = true;
        } else if (key(w[w.length - 1]) === endR) {
          ring = ring.concat(w.slice(0, -1).reverse());
          used[j] = true;
          extended = true;
        }
        if (extended) break;
      }
      if (!extended) break;
      closed = key(ring[0]) === key(ring[ring.length - 1]);
    }
    if (ring.length > 3) rings.push(ring);
  }
  return rings;
}

// Douglas-Peucker sur coordonnées projetées en mètres approx.
function simplify(points, tolM) {
  const lat0 = points[0][1];
  const mx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const my = 110540;
  const proj = points.map(([lon, lat]) => [lon * mx, lat * my]);
  const keep = new Array(points.length).fill(false);
  keep[0] = keep[points.length - 1] = true;
  const stack = [[0, points.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let maxD = 0;
    let idx = -1;
    const [ax, ay] = proj[a];
    const [bx, by] = proj[b];
    const dx = bx - ax;
    const dy = by - ay;
    const len2 = dx * dx + dy * dy || 1;
    for (let i = a + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((proj[i][0] - ax) * dx + (proj[i][1] - ay) * dy) / len2));
      const px = ax + t * dx;
      const py = ay + t * dy;
      const d = Math.hypot(proj[i][0] - px, proj[i][1] - py);
      if (d > maxD) {
        maxD = d;
        idx = i;
      }
    }
    if (maxD > tolM && idx > 0) {
      keep[idx] = true;
      stack.push([a, idx], [idx, b]);
    }
  }
  return points.filter((_, i) => keep[i]);
}

function ringAreaKm2(ring) {
  // aire planaire approx (projection locale), en km²
  const lat0 = ring[0][1];
  const mx = 111.32 * Math.cos((lat0 * Math.PI) / 180);
  const my = 110.54;
  let s = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    const [x1, y1] = [ring[i][0] * mx, ring[i][1] * my];
    const [x2, y2] = [ring[i + 1][0] * mx, ring[i + 1][1] * my];
    s += x1 * y2 - x2 * y1;
  }
  return Math.abs(s / 2);
}

for (const f of files) {
  const data = JSON.parse(fs.readFileSync(path.join(DIR, f), "utf8"));
  const rel = data.elements && data.elements[0];
  if (!rel) {
    console.error("VIDE:", f);
    continue;
  }
  const rings = stitchRings(rel.members).map((r) => simplify(r, TOL_METERS));
  // ne garder que les anneaux significatifs (> 0.2 km²)
  const kept = rings.filter((r) => ringAreaKm2(r) > 0.2);
  const areaKm2 = kept.reduce((s, r) => s + ringAreaKm2(r), 0);
  out.push({
    name: rel.tags.name,
    slug: slugify(rel.tags.name),
    osmId: rel.id,
    areaKm2: Math.round(areaKm2 * 10) / 10,
    rings: kept,
  });
  console.log(rel.tags.name, "| anneaux:", kept.length, "| pts:", kept.reduce((s, r) => s + r.length, 0), "| km²:", Math.round(areaKm2 * 10) / 10);
}

fs.writeFileSync(path.join(__dirname, "mtl_boroughs.json"), JSON.stringify(out));
console.log("écrit mtl_boroughs.json —", out.length, "arrondissements");

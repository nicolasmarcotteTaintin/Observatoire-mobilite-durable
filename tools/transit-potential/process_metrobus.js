// Condense les parcours Métrobus (RTC) : un tracé par ligne (ref),
// segments = ways du parcours (une direction suffit), simplifiés.
const fs = require("fs");
const d = JSON.parse(fs.readFileSync("metrobus_raw.json", "utf8"));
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
for (const rel of d.elements) {
  if (byRef[rel.tags.ref]) continue;
  const segs = rel.members
    .filter((m) => m.type === "way" && m.geometry && (m.role === "" || m.role === "forward" || m.role === "backward"))
    .map((m) => simplify(m.geometry.map((p) => [p.lon, p.lat]), 25))
    .filter((seg) => seg.length > 1);
  byRef[rel.tags.ref] = { ref: rel.tags.ref, name: `Métrobus ${rel.tags.ref}`, colour: rel.tags.colour || "#97BF0D", segs };
}
fs.writeFileSync("metrobus.json", JSON.stringify({ lines: Object.values(byRef), stations: [] }));
console.log("lignes:", Object.keys(byRef).sort().join(","), "| points:",
  Object.values(byRef).reduce((s, l) => s + l.segs.reduce((x, r) => x + r.length, 0), 0));

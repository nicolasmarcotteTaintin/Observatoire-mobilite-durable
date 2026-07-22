// Extrait les secteurs de recensement de la RMR de Montréal (CTUID 462*)
// du fichier de limites cartographiques 2021 (SHP/DBF, projection Lambert
// Statistique Canada), reprojette en lon/lat, simplifie, écrit mtl_tracts.json.
const fs = require("fs");

const TOL = 35; // m

// --- inverse Lambert conformal conic (GRS80 / paramètres du .prj) ---
const a = 6378137;
const f = 1 / 298.2572221008916;
const e2 = 2 * f - f * f;
const e = Math.sqrt(e2);
const D2R = Math.PI / 180;
const phi1 = 49 * D2R, phi2 = 77 * D2R, phi0 = 63.390675 * D2R;
const lam0 = -91.86666666666666 * D2R;
const FE = 6200000, FN = 3000000;
const mfn = (p) => Math.cos(p) / Math.sqrt(1 - e2 * Math.sin(p) ** 2);
const tfn = (p) =>
  Math.tan(Math.PI / 4 - p / 2) / ((1 - e * Math.sin(p)) / (1 + e * Math.sin(p))) ** (e / 2);
const m1 = mfn(phi1), m2 = mfn(phi2);
const t1 = tfn(phi1), t2 = tfn(phi2), t0 = tfn(phi0);
const n = (Math.log(m1) - Math.log(m2)) / (Math.log(t1) - Math.log(t2));
const F = m1 / (n * t1 ** n);
const rho0 = a * F * t0 ** n;
function inverse(x, y) {
  const xp = x - FE;
  const yp = rho0 - (y - FN);
  const rho = Math.sign(n) * Math.hypot(xp, yp);
  const theta = Math.atan2(xp, yp);
  const t = (rho / (a * F)) ** (1 / n);
  const lam = theta / n + lam0;
  let phi = Math.PI / 2 - 2 * Math.atan(t);
  for (let i = 0; i < 8; i++) {
    phi = Math.PI / 2 - 2 * Math.atan(t * ((1 - e * Math.sin(phi)) / (1 + e * Math.sin(phi))) ** (e / 2));
  }
  return [lam / D2R, phi / D2R];
}

// --- DBF : liste des CTUID (ordre des enregistrements = ordre du SHP) ---
const dbf = fs.readFileSync("lct_000b21a_e.dbf");
const numRec = dbf.readUInt32LE(4);
const headerSize = dbf.readUInt16LE(8);
const recordSize = dbf.readUInt16LE(10);
const fields = [];
for (let off = 32; dbf[off] !== 0x0d; off += 32) {
  const name = dbf.toString("ascii", off, off + 11).replace(/\0.*$/, "");
  const len = dbf[off + 16];
  fields.push({ name, len });
}
const ctIdx = fields.findIndex((f) => f.name === "CTUID");
if (ctIdx < 0) throw new Error("CTUID absent: " + fields.map((f) => f.name).join(","));
const ctuids = [];
for (let r = 0; r < numRec; r++) {
  let off = headerSize + r * recordSize + 1;
  for (let i = 0; i < ctIdx; i++) off += fields[i].len;
  ctuids.push(dbf.toString("ascii", off, off + fields[ctIdx].len).trim());
}
console.log("enregistrements DBF:", numRec, "| champs:", fields.map((f) => f.name).join(","));

// --- SHP : polygones (type 5) ---
const shp = fs.readFileSync("lct_000b21a_e.shp");
let off = 100;
let rec = 0;
const tracts = [];

function simplify(points, tolM) {
  const lat0 = points[0][1];
  const mx = 111320 * Math.cos(lat0 * D2R);
  const my = 110540;
  const proj = points.map(([lon, lat]) => [lon * mx, lat * my]);
  const keep = new Array(points.length).fill(false);
  keep[0] = keep[points.length - 1] = true;
  const stack = [[0, points.length - 1]];
  while (stack.length) {
    const [s, b] = stack.pop();
    let maxD = 0, idx = -1;
    const [ax, ay] = proj[s];
    const [bx, by] = proj[b];
    const dx = bx - ax, dy = by - ay;
    const len2 = dx * dx + dy * dy || 1;
    for (let i = s + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((proj[i][0] - ax) * dx + (proj[i][1] - ay) * dy) / len2));
      const d = Math.hypot(proj[i][0] - (ax + t * dx), proj[i][1] - (ay + t * dy));
      if (d > maxD) { maxD = d; idx = i; }
    }
    if (maxD > tolM && idx > 0) { keep[idx] = true; stack.push([s, idx], [idx, b]); }
  }
  return points.filter((_, i) => keep[i]);
}

function ringAreaKm2(ring) {
  const lat0 = ring[0][1];
  const mx = 111.32 * Math.cos(lat0 * D2R);
  const my = 110.54;
  let s = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    s += ring[i][0] * mx * ring[i + 1][1] * my - ring[i + 1][0] * mx * ring[i][1] * my;
  }
  return Math.abs(s / 2);
}

while (off < shp.length) {
  const contentLen = shp.readUInt32BE(off + 4) * 2;
  const shapeType = shp.readUInt32LE(off + 8);
  const ctuid = ctuids[rec];
  if (shapeType === 5 && ctuid && ctuid.startsWith("462")) {
    const numParts = shp.readUInt32LE(off + 44);
    const numPoints = shp.readUInt32LE(off + 48);
    const partsOff = off + 52;
    const pointsOff = partsOff + 4 * numParts;
    const parts = [];
    for (let i = 0; i < numParts; i++) parts.push(shp.readUInt32LE(partsOff + 4 * i));
    parts.push(numPoints);
    const rings = [];
    for (let p = 0; p < numParts; p++) {
      const ring = [];
      for (let i = parts[p]; i < parts[p + 1]; i++) {
        const x = shp.readDoubleLE(pointsOff + 16 * i);
        const y = shp.readDoubleLE(pointsOff + 16 * i + 8);
        ring.push(inverse(x, y));
      }
      const simp = simplify(ring, TOL);
      if (simp.length > 3) rings.push(simp);
    }
    // ne garder que les anneaux extérieurs significatifs (les trous sont rares
    // et invisibles à cette échelle)
    const kept = rings.filter((r) => ringAreaKm2(r) > 0.005);
    if (kept.length) tracts.push({ id: ctuid, rings: kept });
  }
  off += 8 + contentLen;
  rec++;
}

fs.writeFileSync("mtl_tracts.json", JSON.stringify(tracts));
const pts = tracts.reduce((s, t) => s + t.rings.reduce((x, r) => x + r.length, 0), 0);
console.log("secteurs RMR Montréal:", tracts.length, "| points:", pts);

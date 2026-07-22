// Affecte chaque secteur de recensement (CT) de Montréal/Longueuil à un
// arrondissement : vote majoritaire des points représentatifs de ses AD
// (GAF 2021) via point-dans-polygone sur les anneaux lon/lat de cmm_units.json.
const fs = require("fs");
const readline = require("readline");

const units = JSON.parse(fs.readFileSync("cmm_units.json", "utf8")).filter((u) => u.type === "arrondissement");

function inRing(pt, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > pt[1] !== yj > pt[1] && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function boroughOf(lon, lat) {
  for (const u of units) {
    for (const ring of u.rings) {
      if (inRing([lon, lat], ring)) return u.slug;
    }
  }
  return null;
}

(async () => {
  const rl = readline.createInterface({ input: fs.createReadStream("2021_92-151_X.csv") });
  let header = null, idx = {};
  const seen = new Set();
  const votes = {}; // CTUID -> {slug: count}
  for await (const line of rl) {
    const parts = line.split(",");
    if (!header) {
      header = parts;
      parts.forEach((h, i) => (idx[h.replace(/"/g, "")] = i));
      continue;
    }
    const csd = parts[idx.CSDUID_SDRIDU].replace(/"/g, "");
    if (csd !== "2466023" && csd !== "2458227") continue;
    const da = parts[idx.DAUID_ADIDU].replace(/"/g, "");
    if (seen.has(da)) continue;
    seen.add(da);
    const ct = parts[idx.CTUID_SRIDU].replace(/"/g, "");
    const lat = Number(parts[idx.DARPLAT_ADLAT]);
    const lon = Number(parts[idx.DARPLONG_ADLONG]);
    const slug = boroughOf(lon, lat);
    if (!slug) continue;
    (votes[ct] = votes[ct] || {})[slug] = (votes[ct][slug] || 0) + 1;
  }
  const assign = {};
  for (const [ct, v] of Object.entries(votes)) {
    assign[ct] = Object.entries(v).sort((a, b) => b[1] - a[1])[0][0];
  }
  fs.writeFileSync("ct_assign.json", JSON.stringify(assign));
  console.log("AD uniques:", seen.size, "| CT affectés:", Object.keys(assign).length);
  const per = {};
  Object.values(assign).forEach((s) => (per[s] = (per[s] || 0) + 1));
  console.log(Object.entries(per).sort((a,b)=>b[1]-a[1]).map(([s, n]) => `${s}:${n}`).join(" "));
})();

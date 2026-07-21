// Génère data/transit-potential.js pour le site :
// géométrie simplifiée (OSM) projetée en viewBox + indicateurs par arrondissement.
const fs = require("fs");
const path = require("path");

const boroughs = JSON.parse(fs.readFileSync(path.join(__dirname, "mtl_boroughs.json"), "utf8"));

// Arrêts par relation OSM (stops/s<relid>.json : 3 counts bus/métro/train)
const stops = {};
const stopsDir = path.join(__dirname, "stops");
for (const f of fs.readdirSync(stopsDir).filter((x) => /^s\d+\.json$/.test(x))) {
  const relid = Number(f.slice(1, -5));
  const d = JSON.parse(fs.readFileSync(path.join(stopsDir, f), "utf8"));
  const counts = d.elements.map((e) => Number(e.tags.total || 0));
  stops[relid] = { bus: counts[0] || 0, metro: counts[1] || 0, train: counts[2] || 0 };
}

// Indicateurs socio-économiques par arrondissement.
// population : Recensement 2021 (Statistique Canada / Ville de Montréal).
// revenuMedian : revenu médian des ménages 2020 ($), Recensement 2021 — chiffres
//   arrondis tirés des profils publiés (ordre de grandeur, à valider).
// vehiculesPer1000 : véhicules de promenade / 1 000 habitants (SAAQ ~2021,
//   ordres de grandeur publiés par la Ville / AMD — à valider).
const SOCIO = {
  "ville-marie": { population: 103017, revenuMedian: 58000, vehiculesPer1000: 320 },
  "le-plateau-mont-royal": { population: 110329, revenuMedian: 62000, vehiculesPer1000: 270 },
  "lachine": { population: 46971, revenuMedian: 61000, vehiculesPer1000: 520 },
  "riviere-des-prairies-pointe-aux-trembles": { population: 114434, revenuMedian: 68000, vehiculesPer1000: 570 },
  "anjou": { population: 45288, revenuMedian: 58000, vehiculesPer1000: 560 },
  "mercier-hochelaga-maisonneuve": { population: 145589, revenuMedian: 55500, vehiculesPer1000: 420 },
  "montreal-nord": { population: 86857, revenuMedian: 48000, vehiculesPer1000: 440 },
  "ahuntsic-cartierville": { population: 134245, revenuMedian: 60500, vehiculesPer1000: 440 },
  "villeray-saint-michel-parc-extension": { population: 144814, revenuMedian: 49500, vehiculesPer1000: 360 },
  "saint-leonard": { population: 80983, revenuMedian: 54000, vehiculesPer1000: 540 },
  "rosemont-la-petite-patrie": { population: 146501, revenuMedian: 59500, vehiculesPer1000: 350 },
  "outremont": { population: 26505, revenuMedian: 93000, vehiculesPer1000: 420 },
  "lasalle": { population: 82933, revenuMedian: 59000, vehiculesPer1000: 510 },
  "verdun": { population: 72820, revenuMedian: 63000, vehiculesPer1000: 390 },
  "le-sud-ouest": { population: 84930, revenuMedian: 64000, vehiculesPer1000: 380 },
  "saint-laurent": { population: 104366, revenuMedian: 65000, vehiculesPer1000: 520 },
  "cote-des-neiges-notre-dame-de-grace": { population: 173729, revenuMedian: 55000, vehiculesPer1000: 380 },
  "pierrefonds-roxboro": { population: 73194, revenuMedian: 78000, vehiculesPer1000: 600 },
  "l-ile-bizard-sainte-genevieve": { population: 18948, revenuMedian: 92000, vehiculesPer1000: 680 },
};

// Projection lon/lat -> viewBox (mercator-approx locale, y inversé)
const W = 940;
const H = 620;
const PAD = 14;
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
const latMid = 45.55;
const kx = Math.cos((latMid * Math.PI) / 180);
for (const b of boroughs) {
  for (const ring of b.rings) {
    for (const [lon, lat] of ring) {
      const x = lon * kx;
      const y = -lat;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    }
  }
}
const scale = Math.min((W - 2 * PAD) / (maxX - minX), (H - 2 * PAD) / (maxY - minY));
const px = (lon, lat) => [
  Math.round(((lon * kx - minX) * scale + PAD) * 10) / 10,
  Math.round(((-lat - minY) * scale + PAD) * 10) / 10,
];

const rows = boroughs.map((b) => {
  const socio = SOCIO[b.slug];
  if (!socio) throw new Error("socio manquant: " + b.slug);
  const st = stops[b.osmId] || { bus: 0, metro: 0, train: 0 };
  return {
    slug: b.slug,
    name: b.name,
    areaKm2: b.areaKm2,
    ...socio,
    arretsBus: st.bus,
    stationsMetro: st.metro,
    garesTrain: st.train,
    rings: b.rings.map((ring) => ring.map(([lon, lat]) => px(lon, lat))),
  };
});

rows.sort((a, b) => a.name.localeCompare(b.name, "fr"));

const payload = {
  updated: "2026-07",
  view: { width: W, height: H },
  arrondissements: rows,
};

const js = `// Potentiel non réalisé de transport en commun — Montréal, par arrondissement.
// Géométrie : OpenStreetMap (ODbL), limites d'arrondissements simplifiées (~45 m).
// Desserte : arrêts de bus, stations de métro et gares comptés dans OSM (juillet 2026).
// Population : Recensement 2021. Revenu médian des ménages (2020, $) et véhicules
// de promenade / 1 000 habitants (SAAQ ~2021) : ordres de grandeur publiés, à valider.
window.OBS_TRANSIT_POTENTIEL = ${JSON.stringify(payload)};
`;

const target = path.join(__dirname, "..", "..", "..", "..", "..", "home", "user"); // non utilisé
fs.writeFileSync(path.join(__dirname, "transit-potential.js"), js);
const kb = Math.round(js.length / 102.4) / 10;
console.log("écrit transit-potential.js —", rows.length, "arrondissements,", kb, "Ko");
rows.forEach((r) =>
  console.log(
    ` ${r.name}: pop ${r.population}, ${r.vehiculesPer1000}/1000 veh, ${r.revenuMedian}$ méd., bus ${r.arretsBus}, métro ${r.stationsMetro}, gares ${r.garesTrain}, ${r.areaKm2} km²`,
  ),
);

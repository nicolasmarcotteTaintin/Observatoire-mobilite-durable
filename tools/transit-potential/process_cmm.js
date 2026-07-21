// Assemble les unités de la carte CMM :
//  - 82 municipalités CMM (OSM admin_level=8, filtrées par MUN.csv), sauf
//    Montréal et Longueuil remplacées par leurs arrondissements ;
//  - 19 arrondissements de Montréal (boroughs/b*.json) ;
//  - 3 arrondissements de Longueuil (lgl_arr.json).
// Sortie : cmm_units.json + units.txt (relid nom, pour le comptage des arrêts).
const fs = require("fs");
const path = require("path");

const TOL = 60; // m — carte plus large que l'île, simplification un peu plus forte

const norm = (s) =>
  s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/œ/g, "oe")
    .replace(/['’]/g, " ")
    .replace(/[–—-]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();

const slugify = (s) =>
  s
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/œ/g, "oe")
    .replace(/['’]/g, "-")
    .replace(/[–—]/g, "-")
    .replace(/[^a-zA-Z0-9-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .toLowerCase();

// --- MUN.csv : mcode, nom, population, appartenance CMM ---
function parseCSV(t) {
  const rows = [];
  let row = [], cur = "", inQ = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (inQ) {
      if (c === '"') { if (t[i + 1] === '"') { cur += '"'; i++; } else inQ = false; }
      else cur += c;
    } else {
      if (c === '"') inQ = true;
      else if (c === ",") { row.push(cur); cur = ""; }
      else if (c === "\n") { row.push(cur.replace(/\r$/, "")); rows.push(row); row = []; cur = ""; }
      else cur += c;
    }
  }
  if (cur || row.length) { row.push(cur); rows.push(row); }
  return rows;
}
const munRows = parseCSV(fs.readFileSync(path.join(__dirname, "MUN.csv"), "utf8").replace(/^﻿/, ""));
const H = Object.fromEntries(munRows[0].map((h, i) => [h, i]));
const cmm = munRows
  .slice(1)
  .filter((r) => /montr/i.test(r[H.mcm] || ""))
  .map((r) => ({
    mcode: r[H.mcode],
    nom: r[H.munnom],
    population: Number(r[H.mpopul]) || 0,
  }));
console.log("municipalités CMM (MUN.csv):", cmm.length);
const byNorm = new Map(cmm.map((m) => [norm(m.nom), m]));

// --- géométrie : anneaux + simplification (mêmes algos que process_boroughs) ---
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
        if (key(w[0]) === endR) { ring = ring.concat(w.slice(1)); used[j] = true; extended = true; }
        else if (key(w[w.length - 1]) === endR) { ring = ring.concat(w.slice(0, -1).reverse()); used[j] = true; extended = true; }
        if (extended) break;
      }
      if (!extended) break;
      closed = key(ring[0]) === key(ring[ring.length - 1]);
    }
    if (ring.length > 3) rings.push(ring);
  }
  return rings;
}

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
    let maxD = 0, idx = -1;
    const [ax, ay] = proj[a];
    const [bx, by] = proj[b];
    const dx = bx - ax, dy = by - ay;
    const len2 = dx * dx + dy * dy || 1;
    for (let i = a + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((proj[i][0] - ax) * dx + (proj[i][1] - ay) * dy) / len2));
      const d = Math.hypot(proj[i][0] - (ax + t * dx), proj[i][1] - (ay + t * dy));
      if (d > maxD) { maxD = d; idx = i; }
    }
    if (maxD > tolM && idx > 0) { keep[idx] = true; stack.push([a, idx], [idx, b]); }
  }
  return points.filter((_, i) => keep[i]);
}

function ringAreaKm2(ring) {
  const lat0 = ring[0][1];
  const mx = 111.32 * Math.cos((lat0 * Math.PI) / 180);
  const my = 110.54;
  let s = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    s += ring[i][0] * mx * ring[i + 1][1] * my - ring[i + 1][0] * mx * ring[i][1] * my;
  }
  return Math.abs(s / 2);
}

function toUnit(rel, extra) {
  const rings = stitchRings(rel.members)
    .map((r) => simplify(r, TOL))
    .filter((r) => ringAreaKm2(r) > 0.15);
  return {
    name: rel.tags.name,
    slug: slugify(rel.tags.name),
    osmId: rel.id,
    areaKm2: Math.round(rings.reduce((s, r) => s + ringAreaKm2(r), 0) * 10) / 10,
    rings,
    ...extra,
  };
}

const units = [];

// municipalités (sauf Montréal / Longueuil)
const munisGeo = JSON.parse(fs.readFileSync(path.join(__dirname, "cmm_munis.json"), "utf8")).elements;
let matched = 0;
for (const rel of munisGeo) {
  const m = byNorm.get(norm(rel.tags.name || ""));
  if (!m) { console.log("  hors CMM (ignoré):", rel.tags.name); continue; }
  matched++;
  if (m.nom === "Montréal" || m.nom === "Longueuil") continue; // remplacées par arrondissements
  units.push(toUnit(rel, { type: "municipalite", parent: null, mcode: m.mcode, population: m.population }));
}
console.log("municipalités appariées:", matched);

// arrondissements de Montréal
const mtl = cmm.find((m) => m.nom === "Montréal");
for (const f of fs.readdirSync(path.join(__dirname, "boroughs")).filter((x) => /^b\d+\.json$/.test(x))) {
  const rel = JSON.parse(fs.readFileSync(path.join(__dirname, "boroughs", f), "utf8")).elements[0];
  units.push(toUnit(rel, { type: "arrondissement", parent: "Montréal", mcode: mtl.mcode, population: null }));
}

// arrondissements de Longueuil
const lgl = cmm.find((m) => m.nom === "Longueuil");
for (const rel of JSON.parse(fs.readFileSync(path.join(__dirname, "lgl_arr.json"), "utf8")).elements) {
  units.push(toUnit(rel, { type: "arrondissement", parent: "Longueuil", mcode: lgl.mcode, population: null }));
}

fs.writeFileSync(path.join(__dirname, "cmm_units.json"), JSON.stringify(units));
fs.writeFileSync(
  path.join(__dirname, "units.txt"),
  units.map((u) => `${u.osmId} ${u.name}`).join("\n") + "\n",
);
const pts = units.reduce((s, u) => s + u.rings.reduce((a, r) => a + r.length, 0), 0);
console.log("unités totales:", units.length, "| points:", pts);

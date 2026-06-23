#!/usr/bin/env python3
"""Valide les contributions de sections et compile data/contributions.js.

Une contribution est un fichier `contributions/<slug>.md` composé d'un frontmatter
JSON (entre deux lignes `---`) suivi du texte d'analyse en paragraphes Markdown
simples. Aucune dépendance externe (Python 3.9+), aucun HTML n'est généré : le
texte est transporté tel quel et rendu côté client via textContent.

Usage:
    python3 scripts/build_contributions.py          # valide et écrit data/contributions.js
    python3 scripts/build_contributions.py --check   # valide seulement (CI), n'écrit rien
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRIB_DIR = ROOT / "contributions"
OUTPUT = ROOT / "data" / "contributions.js"

ALLOWED_PAGES = {"velo", "pietons", "automobile", "general"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED = ["titre", "eyebrow", "page", "resume", "sources", "auteur", "date"]
KNOWN_KEYS = {
    "slug", "titre", "eyebrow", "page", "resume", "indicateurs",
    "tableau", "sources", "methodo", "auteur", "date", "licence",
}


def split_frontmatter(text: str):
    """Retourne (meta_json_str, body_str). Lève ValueError si le frontmatter est absent."""
    lines = text.split("\n")
    fences = [i for i, line in enumerate(lines) if line.strip() == "---"]
    if len(fences) < 2:
        raise ValueError(
            "frontmatter JSON manquant : le fichier doit commencer par une ligne '---', "
            "le bloc JSON, puis une ligne '---'."
        )
    open_i, close_i = fences[0], fences[1]
    meta_str = "\n".join(lines[open_i + 1:close_i])
    body = "\n".join(lines[close_i + 1:])
    return meta_str, body


def paragraphs_of(body: str):
    return [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]


def validate(meta, paragraphs, slug_fallback):
    """Retourne (contribution_normalisée | None, [erreurs])."""
    errors = []

    if not isinstance(meta, dict):
        return None, ["le frontmatter doit être un objet JSON."]

    for key in meta:
        if key not in KNOWN_KEYS:
            errors.append(f"champ inconnu : « {key} » (vérifiez l'orthographe).")

    for key in REQUIRED:
        if key not in meta or meta[key] in (None, "", [], {}):
            errors.append(f"champ requis manquant ou vide : « {key} ».")

    def is_str(key, lo=1, hi=10_000):
        v = meta.get(key)
        if key in meta and (not isinstance(v, str) or not (lo <= len(v.strip()) <= hi)):
            errors.append(f"« {key} » doit être une chaîne de {lo} à {hi} caractères.")

    is_str("titre", 6, 120)
    is_str("eyebrow", 2, 40)
    is_str("resume", 20, 400)
    is_str("auteur", 2, 80)
    is_str("methodo", 0, 600)
    is_str("licence", 1, 40)

    page = meta.get("page")
    if page is not None and page not in ALLOWED_PAGES:
        errors.append(f"« page » doit être l'une de {sorted(ALLOWED_PAGES)} (reçu : {page!r}).")

    slug = meta.get("slug", slug_fallback)
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        errors.append(f"« slug » invalide : {slug!r} (attendu : minuscules-et-tirets).")

    date = meta.get("date")
    if isinstance(date, str) and DATE_RE.match(date):
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            errors.append(f"« date » n'est pas une date réelle : {date!r}.")
    elif "date" in meta:
        errors.append(f"« date » doit être au format AAAA-MM-JJ (reçu : {date!r}).")

    sources = meta.get("sources")
    if isinstance(sources, list):
        if not sources:
            errors.append("« sources » doit contenir au moins une source.")
        for i, src in enumerate(sources):
            if not isinstance(src, dict):
                errors.append(f"sources[{i}] doit être un objet {{label, url}}.")
                continue
            if not isinstance(src.get("label"), str) or len(src.get("label", "").strip()) < 2:
                errors.append(f"sources[{i}].label manquant ou trop court.")
            url = src.get("url")
            if not isinstance(url, str) or not URL_RE.match(url):
                errors.append(f"sources[{i}].url doit commencer par http:// ou https:// (reçu : {url!r}).")
    elif "sources" in meta:
        errors.append("« sources » doit être une liste.")

    indicateurs = meta.get("indicateurs")
    if indicateurs is not None:
        if not isinstance(indicateurs, list) or len(indicateurs) > 6:
            errors.append("« indicateurs » doit être une liste d'au plus 6 éléments.")
        else:
            for i, ind in enumerate(indicateurs):
                if not isinstance(ind, dict):
                    errors.append(f"indicateurs[{i}] doit être un objet {{label, valeur, note?}}.")
                    continue
                if not isinstance(ind.get("label"), str) or not ind.get("label", "").strip():
                    errors.append(f"indicateurs[{i}].label manquant.")
                if not isinstance(ind.get("valeur"), str) or not ind.get("valeur", "").strip():
                    errors.append(f"indicateurs[{i}].valeur manquant (doit être une chaîne).")

    tableau = meta.get("tableau")
    if tableau is not None:
        if not isinstance(tableau, dict):
            errors.append("« tableau » doit être un objet {colonnes, lignes}.")
        else:
            cols = tableau.get("colonnes")
            rows = tableau.get("lignes")
            if not isinstance(cols, list) or not cols or not all(isinstance(c, str) for c in cols):
                errors.append("« tableau.colonnes » doit être une liste non vide de chaînes.")
                cols = []
            if not isinstance(rows, list) or not rows:
                errors.append("« tableau.lignes » doit être une liste non vide.")
            else:
                for i, row in enumerate(rows):
                    if not isinstance(row, list) or not all(isinstance(c, (str, int, float)) for c in row):
                        errors.append(f"tableau.lignes[{i}] doit être une liste de chaînes ou nombres.")
                    elif cols and len(row) != len(cols):
                        errors.append(
                            f"tableau.lignes[{i}] a {len(row)} cellules pour {len(cols)} colonnes."
                        )

    if not paragraphs:
        errors.append("le corps de l'analyse est vide : ajoutez au moins un paragraphe sous le frontmatter.")

    if errors:
        return None, errors

    contribution = {
        "slug": slug,
        "titre": meta["titre"].strip(),
        "eyebrow": meta["eyebrow"].strip(),
        "page": page,
        "resume": meta["resume"].strip(),
        "paragraphes": paragraphs,
        "indicateurs": indicateurs or [],
        "tableau": tableau or None,
        "sources": sources,
        "methodo": (meta.get("methodo") or "").strip(),
        "auteur": meta["auteur"].strip(),
        "date": date,
        "licence": (meta.get("licence") or "CC BY 4.0").strip(),
    }
    return contribution, []


def main() -> int:
    check_only = "--check" in sys.argv[1:]

    if not CONTRIB_DIR.exists():
        print(f"Dossier absent : {CONTRIB_DIR.relative_to(ROOT)}", file=sys.stderr)
        return 1

    files = sorted(
        p for p in CONTRIB_DIR.glob("*.md") if not p.name.startswith("_")
    )

    contributions = []
    slugs = {}
    total_errors = 0

    for path in files:
        rel = path.relative_to(ROOT)
        try:
            meta_str, body = split_frontmatter(path.read_text(encoding="utf-8"))
            meta = json.loads(meta_str)
        except ValueError as exc:
            print(f"✗ {rel}: {exc}", file=sys.stderr)
            total_errors += 1
            continue
        except json.JSONDecodeError as exc:
            print(f"✗ {rel}: frontmatter JSON invalide ({exc}).", file=sys.stderr)
            total_errors += 1
            continue

        contribution, errors = validate(meta, paragraphs_of(body), path.stem)
        if errors:
            for err in errors:
                print(f"✗ {rel}: {err}", file=sys.stderr)
            total_errors += len(errors)
            continue

        slug = contribution["slug"]
        if slug in slugs:
            print(f"✗ {rel}: slug en double « {slug} » (déjà dans {slugs[slug]}).", file=sys.stderr)
            total_errors += 1
            continue
        slugs[slug] = rel.name
        contributions.append(contribution)
        print(f"✓ {rel}")

    if total_errors:
        print(f"\n{total_errors} erreur(s). Aucune écriture.", file=sys.stderr)
        return 1

    contributions.sort(key=lambda c: (c["date"], c["titre"]), reverse=True)

    if check_only:
        print(f"\n{len(contributions)} contribution(s) valide(s). (--check : rien écrit.)")
        return 0

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        "window.OBS_CONTRIBUTIONS = "
        + json.dumps(contributions, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(f"\n{len(contributions)} contribution(s) → {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

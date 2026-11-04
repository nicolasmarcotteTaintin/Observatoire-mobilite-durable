#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extrait les tableaux 'Nombre de véhicules en circulation selon le type
d'utilisation, le type de véhicule et la région de résidence du propriétaire'
des dossiers statistiques SAAQ (PDF), sections Promenade.

Sortie : CSV long (annee, region_code, region, categorie, nombre, source)."""
import pdfplumber, re, csv, unicodedata, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "."  # dossier contenant les PDF SAAQ (voir README)

SOURCES = [
    # (fichier, pages 1-based, années des 6 colonnes, nom du tableau)
    ("saaq_dossier_statistique_bilan_2007.pdf", range(150, 156), [2002,2003,2004,2005,2006,2007], "Tableau 86"),
    ("saaq_dossier_statistique_bilan_2009.pdf", range(150, 157), [2004,2005,2006,2007,2008,2009], "Tableau 86"),
    ("saaq_dossier_statistique_bilan_2015.pdf", range(152, 159), [2010,2011,2012,2013,2014,2015], "Tableau 88"),
    ("saaq_bilan_2019_dossier_statistique.pdf", range(164, 171), [2014,2015,2016,2017,2018,2019], "Tableau 88"),
    ("saaq_dossier_statistique_2022.pdf",       range(164, 171), [2017,2018,2019,2020,2021,2022], "Tableau 88"),
]

def norm(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.replace('–', '-').replace('—', '-').replace('’', "'")
    return re.sub(r'\s+', ' ', s).strip().lower()

CATEGORIES = {
    'promenade - automobile$': 'promenade_automobile',
    'promenade - camion leger': 'promenade_camion_leger',
    'promenade - automobile (et|ou) camion leger': 'promenade_auto_ou_camion_leger',
    'promenade - motocyclette': 'promenade_motocyclette',
    'promenade - cyclomoteur': 'promenade_cyclomoteur',
    'promenade - habitation motorisee': 'promenade_habitation_motorisee',
}

NUMTOK = re.compile(r'^[\d]{1,3}$|^\d+$')

def parse_page(page):
    """Retourne liste de lignes; chaque ligne = liste de mots (dict pdfplumber)."""
    words = page.extract_words(x_tolerance=1.2, y_tolerance=2)
    lines = {}
    for w in words:
        key = round(w['top'] / 3.0)
        lines.setdefault(key, []).append(w)
    out = []
    for key in sorted(lines):
        ws = sorted(lines[key], key=lambda w: w['x0'])
        out.append(ws)
    return out

def merge_numbers(words, gap=4.0):
    """Fusionne les tokens numériques adjacents (séparateur de milliers).
    Retourne liste de nombres entiers (ignore les %, les '-' isolés, '*', 'n.d.')."""
    nums = []
    cur, cur_end = None, None
    for w in words:
        t = w['text'].replace(' ', '').replace(' ', '')
        if re.fullmatch(r'\d{1,3}(?:[\d]*)', t):
            if cur is not None and (w['x0'] - cur_end) < gap:
                cur += t
            else:
                if cur is not None:
                    nums.append(cur)
                cur = t
            cur_end = w['x1']
        else:
            if cur is not None:
                nums.append(cur)
                cur, cur_end = None, None
            # les pourcentages type "3,6" ou "-" sont ignorés
    if cur is not None:
        nums.append(cur)
    return [int(n) for n in nums]

REGION_ROW = re.compile(r'^(?P<name>.+?)\s*\((?P<code>\d{2})\)$')

def main():
    rows_out = []
    for fn, pages, years, tableau in SOURCES:
        path = f'{BASE}/{fn}'
        with pdfplumber.open(path) as pdf:
            current_cat = None
            for pno in pages:
                page = pdf.pages[pno - 1]
                for ws in parse_page(page):
                    line_text = ' '.join(w['text'] for w in ws)
                    n = norm(line_text)
                    # entête de catégorie ?
                    matched_cat = None
                    for pat, cat in CATEGORIES.items():
                        if re.match(pat.replace('$', r'\s*\d*$'), n):
                            matched_cat = cat
                            break
                    if matched_cat:
                        current_cat = matched_cat
                        continue
                    # autres sections (institutionnelle etc.) => on coupe
                    if re.match(r'(institutionnelle|circulation restreinte|hors reseau|autres)', n):
                        current_cat = None
                        continue
                    if current_cat is None:
                        continue
                    # ligne de données ?
                    # séparer nom (mots non numériques au début) des valeurs
                    name_words, val_words = [], []
                    for w in ws:
                        t = w['text']
                        if not val_words and not re.match(r'^[\d]', t.replace(' ','')):
                            name_words.append(t)
                        else:
                            val_words.append(w)
                    name = ' '.join(name_words).strip()
                    name = re.sub(r'[¹²³]|\d$', '', name).strip()  # exposants
                    nname = norm(name)
                    m = REGION_ROW.match(name)
                    if m:
                        rname, rcode = m.group('name'), m.group('code')
                    elif nname == 'total':
                        rname, rcode = 'Ensemble du Québec', 'QC'
                    elif nname.startswith('non precisee'):
                        rname, rcode = 'Non précisée', 'NP'
                    else:
                        continue
                    nums = merge_numbers(val_words)
                    if len(nums) < 6:
                        continue
                    vals = nums[:6]
                    for yr, v in zip(years, vals):
                        rows_out.append({
                            'annee': yr, 'region_code': rcode, 'region': rname,
                            'categorie': current_cat, 'nombre': v,
                            'source_fichier': fn, 'source_page': pno, 'source_tableau': tableau,
                        })
    with open(f'{BASE}/saaq_vehicules_promenade_regions_long.csv', 'w', newline='') as f:
        wtr = csv.DictWriter(f, fieldnames=['annee','region_code','region','categorie','nombre','source_fichier','source_page','source_tableau'])
        wtr.writeheader()
        wtr.writerows(rows_out)
    print('rows:', len(rows_out))
    # petit contrôle : valeurs connues
    checks = [
        (2004, '06', 'promenade_automobile', 528270, 'saaq_dossier_statistique_bilan_2007.pdf'),
        (2022, '06', 'promenade_auto_ou_camion_leger', 783883, 'saaq_dossier_statistique_2022.pdf'),
        (2017, 'QC', 'promenade_camion_leger', 1863266, 'saaq_dossier_statistique_2022.pdf'),
        (2004, 'QC', 'promenade_auto_ou_camion_leger', 3724384, 'saaq_dossier_statistique_bilan_2007.pdf'),
    ]
    for yr, rc, cat, expected, src in checks:
        got = [r['nombre'] for r in rows_out if r['annee']==yr and r['region_code']==rc and r['categorie']==cat and r['source_fichier']==src]
        print(f'check {yr} {rc} {cat} [{src}]: expected={expected} got={got} {"OK" if got and got[0]==expected else "MISMATCH"}')

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Vérifie le site généré (rapports/) : liens internes et ancres valides, aucune couleur codée en dur dans le HTML, kWh horaires affichés dans le Journal.

Usage : python outils/verifier_site.py   (code de sortie 1 en cas de problème ; utilisé par GitHub Actions)
"""
import os, re, sys, posixpath, json, html
from urllib.parse import unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemins import OUT

RE_LIEN = re.compile(r"""\b(?:href|src)=(['"])([^'"]*)\1""")
RE_ID = re.compile(r"""\bid=(?:['"]([^'"]+)['"]|([^\s>]+))""")
RE_COUL = re.compile(r"""(?:fill|stroke|color|background(?:-color)?)\s*[:=]\s*['"]?\s*(?:#[0-9a-fA-F]{3,8}\b|rgba?\()""")


def verifier_fenetres_journal(pages):
    """Journal : chaque journée saisie qui a des kWh horaires doit afficher ses deux fenêtres."""
    chemin = os.path.join(OUT, "data", "saison_courante.json")
    if "journal.html" not in pages or not os.path.exists(chemin):
        return ["journal.html : page ou données de la saison absentes, colonnes horaires non vérifiées"]
    with open(chemin, encoding="utf-8") as f:
        e = json.load(f)
    saisie = list(reversed(e.get("saisie", [])))
    if not saisie:
        return []
    horaire = {str(j["date"]): j for j in e.get("horaire", {}).get("jours", [])}
    section = re.search(r"<h2 id='jours'>.*?(<table>.*?</table>)", pages["journal.html"], re.S)
    if not section:
        return ["journal.html : tableau des journées saisies introuvable"]
    lignes = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
               for c in re.findall(r"<t[hd](?:\s[^>]*)?>(.*?)</t[hd]>", tr, re.S)]
              for tr in re.findall(r"<tr>(.*?)</tr>", section.group(1), re.S)]
    titre = "Fenêtres 6–10 / 16–20 h (kWh)"
    if titre not in lignes[0]:
        return ["journal.html : colonne des fenêtres horaires introuvable"]
    col = lignes[0].index(titre)
    lignes = lignes[1:]
    if len(lignes) != len(saisie):
        return [f"journal.html : {len(lignes)} ligne(s) pour {len(saisie)} journée(s) saisie(s)"]
    erreurs = []
    for s, l in zip(saisie, lignes):
        ds = str(s["date"])
        if ds in horaire:
            v = l[col] if col < len(l) else ""
            if not re.fullmatch(r"-?[\d\s\u00a0\u202f]+(?:,\d+)? / -?[\d\s\u00a0\u202f]+(?:,\d+)?", v):
                erreurs.append(f"journal.html : {ds}, kWh des fenêtres 6–10 h / 16–20 h absents ou illisibles")
    return erreurs


def main():
    pages = {}
    for d, _, fs in os.walk(OUT):
        for f in fs:
            if f.endswith(".html"):
                p = os.path.relpath(os.path.join(d, f), OUT).replace(os.sep, "/")
                pages[p] = open(os.path.join(d, f), encoding="utf-8").read()
    ids = {p: {a or b for a, b in RE_ID.findall(h)} for p, h in pages.items()}
    erreurs = []
    for p, h in pages.items():
        for _, v in RE_LIEN.findall(h):
            if not v or v.startswith(("http:", "https:", "mailto:", "data:", "javascript:", "//")):
                continue
            chemin, _, frag = v.partition("#")
            cible = posixpath.normpath(posixpath.join(posixpath.dirname(p), unquote(chemin))) if chemin else p
            if not os.path.exists(os.path.join(OUT, cible)):
                erreurs.append(f"{p} : lien brisé → {v}")
            elif frag and cible.endswith(".html") and frag not in ids.get(cible, set()):
                erreurs.append(f"{p} : ancre absente → {v}")
        if "<style" in h:
            erreurs.append(f"{p} : bloc <style> (le CSS vit dans theme/)")
        for m in RE_COUL.finditer(h):
            erreurs.append(f"{p} : couleur codée en dur « {m.group(0)} » (utiliser une variable du thème)")
    erreurs.extend(verifier_fenetres_journal(pages))
    for e in erreurs[:60]:
        print(e)
    print(f"{len(pages)} pages vérifiées, {len(erreurs)} problème(s).")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())

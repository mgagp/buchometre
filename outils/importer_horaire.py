#!/usr/bin/env python3
"""Import d'un ou plusieurs exports CSV horaires de l'Espace client Hydro-Québec.

Usage : python3 outils/importer_horaire.py EXPORT.csv [AUTRE.csv ...] [--essai]
  --essai : rapport seulement, rien n'est écrit.

Les exports bruts restent HORS du dépôt (numéro de contrat, horaires du ménage) : l'outil refuse un fichier placé
dans le dépôt. Il écrit seulement :
  - data/kwh_blocs_AAAA-AAAA.csv : 5 blocs par jour (0–6, 6–10, 10–16, 16–20, 20–24 h), sans numéro de contrat ;
  - data/saisie_AAAA-AAAA.csv (saison courante) : une ligne par jour manquant, avec 0 bûche (convention : un export
    fourni seul = aucune bûche ; les bûches viennent des messages de Marc), evenement_hq = oui si « kWh Haut » > 0.
Les jours ajoutés ont allumage vide (heure d'allumage inconnue). Jours déjà saisis (l'heure d'allumage est conservée) : les kWh sont comparés (tolérance 0,05 kWh). Un écart est rapporté pour validation, jamais
corrigé. Un kWh vide est complété. Les jours incomplets (moins d'heures que prévu, 23 ou 25 h aux changements
d'heure) sont écartés et signalés. Ensuite : preparer_donnees.py, generer_site.py, verifier_site.py, commit, push.
"""
import csv, io, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemins import RACINE, DATA
from calculs import horaire as H
from calculs.saisons import courante, aujourdhui

REMARQUE = "export horaire HQ"


def fmt_kwh(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def lire_saisie(nom):
    """→ (entête, {date: ligne texte}) en gardant le texte exact des lignes existantes."""
    p = os.path.join(DATA, nom)
    lignes = open(p, encoding="utf-8-sig").read().splitlines()
    ent, corps = lignes[0], {}
    for l in lignes[1:]:
        if l.strip():
            corps[l.split(",", 1)[0].strip()] = l
    return ent, corps


def champs(ent, ligne):
    return dict(zip(ent.split(","), next(csv.reader([ligne]))))


def texte(ent, d):
    s = io.StringIO()
    csv.writer(s, lineterminator="").writerow([d.get(c, "") for c in ent.split(",")])
    return s.getvalue()


def main(args):
    essai = "--essai" in args
    fichiers = [a for a in args if not a.startswith("--")]
    if not fichiers:
        print(__doc__); return 2
    for f in fichiers:
        if os.path.abspath(f).startswith(RACINE + os.sep):
            print(f"REFUS : {os.path.basename(f)} est dans le dépôt. Les exports bruts restent hors du dépôt public."); return 2
    # 1. lecture et fusion des fichiers
    jours, conflits, ecartes = {}, [], {}
    for f in fichiers:
        for d, v in H.journees(H.lire_export(f)).items():
            if not v["complet"]:
                ecartes.setdefault(d, v["motif"]); continue
            if d in jours and not H.egaux(jours[d], v["bloc"]):
                conflits.append(d); continue
            jours[d] = v["bloc"]; ecartes.pop(d, None)
    for d in conflits:
        jours.pop(d, None); ecartes[d] = "deux exports fournis ne concordent pas"
    auj = aujourdhui()
    for d in [d for d in jours if d >= auj]:
        jours.pop(d); ecartes[d] = "jour en cours ou futur"
    s = courante(); deb, fin = dt.date.fromisoformat(s["debut"]), dt.date.fromisoformat(s["fin"])
    R = {k: [] for k in ("blocs_ajoutes", "blocs_identiques", "blocs_ecarts", "ajoutes", "concordants", "completes", "ecarts", "hors_saison")}
    # 2. blocs, par hiver
    par_hiver = {}
    for d, b in jours.items():
        par_hiver.setdefault(H.id_hiver(d), {})[d] = b
    a_ecrire, modifies = {}, set()
    for hid, js in par_hiver.items():
        nom = H.fichier_blocs(hid, s if hid == s["id"] else None)
        ex = H.lire_blocs_fichier(nom)
        for d, b in sorted(js.items()):
            if d.isoformat() in ex:
                (R["blocs_identiques"] if H.egaux(ex[d.isoformat()], b) else R["blocs_ecarts"]).append(d)
            else:
                ex[d.isoformat()] = b; R["blocs_ajoutes"].append(d); modifies.add(nom)
        a_ecrire[nom] = ex
    # 3. saisie de la saison courante
    ent, corps = lire_saisie(s["saisie"])
    modif = False
    for d, b in sorted(jours.items()):
        if not (deb <= d <= fin):
            R["hors_saison"].append(d); continue
        ds = d.isoformat(); evt = "oui" if b["kwh_haut"] > 0 else "non"
        if ds not in corps:
            corps[ds] = texte(ent, {"date": ds, "buches": "0", "allumage": "", "kwh": fmt_kwh(b["kwh"]), "evenement_hq": evt, "jour_temoin": "non",
                                    "stock_compte": "", "remarque": REMARQUE})
            R["ajoutes"].append((d, b["kwh"], evt)); modif = True; continue
        c = champs(ent, corps[ds]); k = H._num(c.get("kwh", ""))
        notes = []
        if k is None:
            c["kwh"] = fmt_kwh(b["kwh"]); corps[ds] = texte(ent, c); modif = True
            R["completes"].append((d, b["kwh"])); continue
        if abs(k - b["kwh"]) > H.TOL:
            notes.append(f"kWh saisis {fmt_kwh(k)}, export {fmt_kwh(b['kwh'])} (écart {b['kwh'] - k:+.2f})")
        saisi_evt = (c.get("evenement_hq", "") or "").strip().lower() in ("oui", "o", "1", "x")
        if saisi_evt != (evt == "oui"):
            notes.append(f"événement saisi « {c.get('evenement_hq', '')} », export kWh Haut {fmt_kwh(b['kwh_haut'])}")
        if notes:
            R["ecarts"].append((d, " ; ".join(notes)))
        else:
            R["concordants"].append((d, k, b["kwh"]))
    # 4. écriture
    if not essai:
        for nom in modifies:
            H.ecrire_blocs_fichier(nom, a_ecrire[nom])
        if modif:
            with open(os.path.join(DATA, s["saisie"]), "w", encoding="utf-8", newline="") as f:
                f.write(ent + "\n" + "\n".join(corps[k] for k in sorted(corps)) + "\n")
    # 5. rapport
    dfr = lambda d: d.isoformat()
    print(f"Import horaire{' (ESSAI : rien écrit)' if essai else ''} : {len(jours)} jour(s) complet(s) lus dans {len(fichiers)} fichier(s).")
    print(f"Blocs : {len(R['blocs_ajoutes'])} ajouté(s), {len(R['blocs_identiques'])} déjà présent(s) et identique(s), {len(R['blocs_ecarts'])} écart(s) ({', '.join(a_ecrire) or 'aucun fichier'}).")
    for d in R["blocs_ecarts"]:
        print(f"  ÉCART blocs {dfr(d)} : différent d'un import précédent (non modifié)")
    print(f"Saisie {s['saisie']} : {len(R['ajoutes'])} jour(s) ajouté(s) (0 bûche), {len(R['concordants'])} concordant(s), "
          f"{len(R['completes'])} kWh complété(s), {len(R['ecarts'])} écart(s) à valider.")
    for d, k, e in R["ajoutes"]:
        print(f"  + {dfr(d)} : 0 bûche, {fmt_kwh(k)} kWh, événement {e}")
    for d, k in R["completes"]:
        print(f"  ~ {dfr(d)} : kWh vide complété par l'export ({fmt_kwh(k)})")
    for d, k, e in R["concordants"]:
        if abs(k - e) > 0.005:
            print(f"  = {dfr(d)} : saisi {fmt_kwh(k)}, export {fmt_kwh(e)} (arrondi)")
    for d, n in R["ecarts"]:
        print(f"  ! {dfr(d)} : {n}")
    if R["hors_saison"]:
        print(f"Hors saison courante ({s['debut']} → {s['fin']}), blocs seulement : {dfr(min(R['hors_saison']))} → {dfr(max(R['hors_saison']))} ({len(R['hors_saison'])} j)")
    for d in sorted(ecartes):
        print(f"  Écarté {dfr(d)} : {ecartes[d]}")
    # garde-fou (issue #14) : jours conservés mais dont la relève n'est pas « R » (réelle)
    non_r = sorted(d for d, b in jours.items() if b.get("qualite", "R") != "R")
    if non_r:
        print(f"Qualité : {len(non_r)} jour(s) dont la relève n'est pas « R » (réelle), conservé(s) avec leur code dans qualite, "
              "mais écarté(s) des analyses horaires (profils, couverture, fenêtres d'événement, calibration) :")
        for d in non_r:
            print(f"  ? {dfr(d)} : qualite {jours[d].get('qualite', '')}")
    else:
        print("Qualité : tous les jours lus ont une relève « R » (réelle).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""kWh horaires d'Hydro-Québec (export CSV de l'Espace client) → 5 blocs par jour (couche calculs, aucun HTML).

Lecture de l'export (ISO-8859-1 ou UTF-8, séparateur « ; », décimales avec virgule), contrôle des journées
(24 h, ou 23 / 25 h aux changements d'heure), agrégation en 5 blocs alignés sur les fenêtres Flex D, puis
indicateurs pour le site : couverture par tranche de température, profil moyen par bloc, rapport fenêtre / jour,
charge de base et kWh réels pendant les fenêtres d'événement contre l'attendu sans feu.

Le fichier horaire brut n'entre jamais dans le dépôt (numéro de contrat, horaires du ménage) : seul l'agrégat
data/kwh_blocs_AAAA-AAAA.csv est versionné et publié.
"""
import csv, io, os, statistics, datetime as dt
from zoneinfo import ZoneInfo
from chemins import DATA

TZ = ZoneInfo("America/Toronto")
UTC = dt.timezone.utc
BLOCS = [("0_6", 0, 6), ("6_10", 6, 10), ("10_16", 10, 16), ("16_20", 16, 20), ("20_24", 20, 24)]
LIB_BLOCS = {"0_6": "0–6 h", "6_10": "6–10 h", "10_16": "10–16 h", "16_20": "16–20 h", "20_24": "20–24 h"}
FENETRES = ("6_10", "16_20")
COLS = ["date", "kwh"] + [f"kwh_{b}" for b, _, _ in BLOCS] + ["kwh_haut", "kwh_min_h", "t_6_10", "t_16_20", "heures", "qualite"]
TOL = 0.05  # kWh : tolérance d'arrondi pour comparer deux sources
TRANCHES = [("≥ 5 °C", 5, 99), ("0 à 5 °C", 0, 5), ("−5 à 0 °C", -5, 0), ("−10 à −5 °C", -10, -5),
            ("−15 à −10 °C", -15, -10), ("< −15 °C", -99, -15)]
CIBLE_TRANCHE = 3   # jours par tranche et par état (2 = minimum, 5 = plafond) : décision du 2026-12-06
MIN_EVT_MESURE = 6  # fenêtres d'événement avec feu avant de remplacer la couverture calculée par la mesure


# ---------------------------------------------------------------- lecture de l'export
def _texte(chemin):
    b = open(chemin, "rb").read()
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("iso-8859-1")


def _num(x):
    x = (x or "").strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if x == "":
        return None
    try:
        return float(x)
    except ValueError:
        return None


def _colonnes(entete):
    """Repère les colonnes par leur nom (insensible à la casse) ; le numéro de contrat est ignoré."""
    c = {}
    for i, n in enumerate(entete):
        k = n.strip().lower()
        if k.startswith("date"):
            c["ts"] = i
        elif k == "kwh bas" or k == "kwh":
            c["bas"] = i
        elif k == "kwh haut":
            c["haut"] = i
        elif k.startswith("code de consommation"):
            c["code"] = i
        elif k.startswith("temp"):
            c["temp"] = i
    if "ts" not in c or "bas" not in c:
        raise ValueError("colonnes « Date et heure » et « kWh bas » (ou « kWh ») introuvables : est-ce bien l'export horaire ?")
    return c


def lire_export(chemin):
    """→ liste de dicts {ts (datetime locale naïve, début de l'intervalle), bas, haut, code, temp}."""
    lignes = list(csv.reader(io.StringIO(_texte(chemin)), delimiter=";"))
    lignes = [l for l in lignes if any(x.strip() for x in l)]
    if not lignes:
        return []
    c = _colonnes(lignes[0])
    out = []
    for l in lignes[1:]:
        ts = l[c["ts"]].strip()
        try:
            t = dt.datetime.fromisoformat(ts.replace("/", "-"))
        except ValueError:
            continue
        g = lambda k: l[c[k]] if k in c and c[k] < len(l) else ""
        out.append({"ts": t, "bas": _num(g("bas")), "haut": _num(g("haut")) or 0.0,
                    "code": (g("code") or "R").strip().upper() or "R", "temp": _num(g("temp"))})
    return out


def heures_du_jour(d):
    """23, 24 ou 25 selon l'heure avancée à Toronto."""
    a = dt.datetime.combine(d, dt.time(), TZ).astimezone(UTC)
    b = dt.datetime.combine(d + dt.timedelta(days=1), dt.time(), TZ).astimezone(UTC)
    return round((b - a).total_seconds() / 3600)


def journees(lignes):
    """Regroupe par jour → {date: {"complet": bool, "motif": str, "bloc": dict | None}}."""
    par_jour = {}
    for r in lignes:
        par_jour.setdefault(r["ts"].date(), []).append(r)
    out = {}
    for d, rs in sorted(par_jour.items()):
        # données aux 15 min : regroupées par heure
        if any(r["ts"].minute for r in rs):
            h = {}
            for r in rs:
                h.setdefault(r["ts"].replace(minute=0), []).append(r)
            rs2 = []
            for k, v in sorted(h.items()):
                manque = len(v) < 4 or any(x["bas"] is None for x in v)
                rs2.append({"ts": k, "bas": None if manque else sum(x["bas"] for x in v), "haut": sum(x["haut"] for x in v),
                            "code": "ND" if manque else max((x["code"] for x in v), key=lambda c: c != "R"),
                            "temp": next((x["temp"] for x in v if x["temp"] is not None), None)})
            rs = rs2
        attendu = heures_du_jour(d)
        # doublons : identiques → un seul ; le jour du retour à l'heure normale, 1 h apparaît deux fois (normal)
        vus, uniq, conflit = {}, [], False
        for r in rs:
            cle = r["ts"]
            if cle in vus and attendu != 25:
                a = vus[cle]
                if a["bas"] is not None and r["bas"] is not None and abs(a["bas"] - r["bas"]) <= 1e-9 and abs(a["haut"] - r["haut"]) <= 1e-9:
                    continue
                conflit = True
            vus[cle] = r; uniq.append(r)
        n = len(uniq)
        if conflit:
            out[d] = {"complet": False, "motif": "heures en double, valeurs différentes", "bloc": None}; continue
        if any(r["bas"] is None or r["code"] == "ND" for r in uniq):
            out[d] = {"complet": False, "motif": f"valeurs manquantes ({n} h reçues)", "bloc": None}; continue
        if n != attendu:
            note = " (jour de changement d'heure)" if attendu != 24 else ""
            out[d] = {"complet": False, "motif": f"{n} h sur {attendu}{note}", "bloc": None}; continue
        tot = lambda r: r["bas"] + r["haut"]
        b = {"date": d.isoformat(), "kwh": round(sum(tot(r) for r in uniq), 2)}
        for k, lo, hi in BLOCS:
            b[f"kwh_{k}"] = round(sum(tot(r) for r in uniq if lo <= r["ts"].hour < hi), 2)
        b["kwh_haut"] = round(sum(r["haut"] for r in uniq), 2)
        b["kwh_min_h"] = round(min(tot(r) for r in uniq), 2)
        for k, lo, hi in (("t_6_10", 6, 10), ("t_16_20", 16, 20)):
            t = [r["temp"] for r in uniq if lo <= r["ts"].hour < hi and r["temp"] is not None]
            b[k] = round(sum(t) / len(t), 1) if t else ""
        b["heures"] = n
        codes = sorted({r["code"] for r in uniq})
        b["qualite"] = "R" if codes == ["R"] else "+".join(codes)
        out[d] = {"complet": True, "motif": "" if b["qualite"] == "R" else f"codes {b['qualite']} (valeurs estimées incluses)", "bloc": b}
    return out


# ---------------------------------------------------------------- fichiers du dépôt
def id_hiver(d):
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}-{y + 1}"


def fichier_blocs(saison_id, saison=None):
    return (saison or {}).get("kwh_blocs") or f"kwh_blocs_{saison_id}.csv"


def lire_blocs_fichier(nom):
    p = os.path.join(DATA, nom)
    if not os.path.exists(p):
        return {}
    with open(p, newline="", encoding="utf-8") as f:
        return {r["date"]: r for r in csv.DictReader(f)}


def ecrire_blocs_fichier(nom, lignes):
    with open(os.path.join(DATA, nom), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        for d in sorted(lignes):
            w.writerow({k: lignes[d].get(k, "") for k in COLS})


def egaux(a, b):
    """Deux lignes de blocs concordent (tolérance d'arrondi)."""
    for k in ["kwh"] + [f"kwh_{x}" for x, _, _ in BLOCS] + ["kwh_haut"]:
        va, vb = _num(str(a.get(k, ""))), _num(str(b.get(k, "")))
        if va is None or vb is None or abs(va - vb) > TOL:
            return False
    return True


# ---------------------------------------------------------------- indicateurs pour le site
def _f(x):
    return float(x) if x not in ("", None) else None


def _tranche(t):
    for lib, lo, hi in TRANCHES:
        if lo <= t < hi:
            return lib
    return None


def _mco(xs, ys):
    """Régression y = a + b x (moindres carrés) → (a, b) ; None si trop peu de points ou d'écart."""
    n = len(xs)
    if n < 6:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-9 or max(xs) - min(xs) < 4:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def allumage_tardif(buches, allumage, k):
    """Vrai si le feu a commencé trop tard pour mesurer la couverture de la fenêtre k.
    Matin (6–10 h) : allumé après 7 h (le plan allume à 6 h). Autre fenêtre : allumé après le début de la fenêtre.
    Heure inconnue : comportement antérieur, la fenêtre reste comptée."""
    if buches <= 0 or not allumage:
        return False
    if k == "6_10":
        return allumage > "07:00"
    debut = next(lo for b, lo, _ in BLOCS if b == k)
    return allumage > f"{debut:02d}:00"


def _plage_bloc(plage):
    return "6_10" if int(plage[:2]) < 12 else "16_20"


def etat(saison, evenements=None):
    """Indicateurs horaires d'une saison. evenements : {date: [plages « HH:MM-HH:MM »]} (données ouvertes HQ)."""
    B = lire_blocs_fichier(fichier_blocs(saison["id"], saison))
    vide = {"n": 0, "jours": [], "tranches": [], "profils": [], "fenetres": {}, "base": None, "evenements": [],
            "couverture_feu": [], "couverture_tardive": [], "fichier": fichier_blocs(saison["id"], saison), "cible": CIBLE_TRANCHE, "min_evt": MIN_EVT_MESURE,
            "n_ecartes_qualite": 0, "ecartes_qualite": []}
    if not B:
        return vide
    E = {}
    p = os.path.join(DATA, saison.get("saisie_enrichie", ""))
    if os.path.exists(p):
        with open(p, newline="", encoding="utf-8") as f:
            E = {r["date"]: r for r in csv.DictReader(f)}
    evenements = evenements or {}
    jours = []
    for ds in sorted(B):
        b = B[ds]; e = E.get(ds)
        if not e or _f(e.get("t_moy")) is None:
            continue
        d = dt.date.fromisoformat(ds)
        buches = _f(e.get("buches")) or 0
        plages = evenements.get(d, [])
        evt = bool(plages) or e.get("evenement_hq_saisi") == "1" or (_f(b.get("kwh_haut")) or 0) > 0
        jours.append({"date": d, "t": float(e["t_moy"]), "dj": _f(e.get("dj18")) or 0, "buches": buches, "allumage": (e.get("allumage") or "").strip(), "evt": evt, "plages": plages,
                      "kwh": float(b["kwh"]), "blocs": {k: float(b[f"kwh_{k}"]) for k, _, _ in BLOCS},
                      "haut": _f(b.get("kwh_haut")) or 0, "min_h": _f(b.get("kwh_min_h")), "qualite": b.get("qualite", "")})
    # garde-fou (issue #14) : un jour dont la relève n'est pas « R » (réelle) reste dans les blocs et la saisie,
    # mais sort des analyses horaires (profils, couverture, fenêtres d'événement, calibration)
    ecartes_qualite = [j["date"] for j in jours if j["qualite"] != "R"]
    jours_analyse = [j for j in jours if j["qualite"] == "R"]
    sans = [j for j in jours_analyse if j["buches"] == 0 and not j["evt"]]
    # couverture par tranche de température
    tr = []
    for lib, _, _ in TRANCHES:
        dans = [j for j in jours_analyse if _tranche(j["t"]) == lib]
        tr.append({"tranche": lib, "sans_feu": sum(1 for j in dans if j["buches"] == 0),
                   "feu": sum(1 for j in dans if j["buches"] > 0 and not j["evt"]),
                   "evenement": sum(1 for j in dans if j["evt"])})
    # profils moyens (kWh par heure de chaque bloc)
    dur = {k: hi - lo for k, lo, hi in BLOCS}
    prof = lambda js: [round(statistics.median(j["blocs"][k] for j in js) / dur[k], 2) for k, _, _ in BLOCS]
    profils = []
    for lib, _, _ in TRANCHES:
        js = [j for j in sans if _tranche(j["t"]) == lib]
        if len(js) >= 2:
            profils.append({"nom": f"Sans feu, {lib} (médiane de {len(js)} j)", "valeurs": prof(js), "type": "sans_feu"})
    for j in [x for x in jours_analyse if x["buches"] > 0][-1:]:
        profils.append({"nom": f"{'Événement' if j['evt'] else 'Feu'} du {j['date'].day} ({int(j['buches'])} bûches)", "valeurs": prof([j]),
                        "type": "evenement" if j["evt"] else "feu"})
    # fenêtres : rapport à la moyenne du jour, modèle kWh = a + b × DJ sur les jours sans feu
    fen = {}
    for k in FENETRES:
        rap = [(j["blocs"][k] / 4) / (j["kwh"] / 24) for j in sans if j["kwh"] > 0]
        fen[k] = {"n": len(rap), "rapport_med": statistics.median(rap) if rap else None,
                  "rapport_min": min(rap) if rap else None, "rapport_max": max(rap) if rap else None,
                  "modele": _mco([j["dj"] for j in sans], [j["blocs"][k] for j in sans])}
    base = statistics.median(j["min_h"] for j in sans if j["min_h"] is not None) if sans else None

    def mesure(j, k):
        f = _mesure(j, k)
        if allumage_tardif(j["buches"], j["allumage"], k):
            f["allumage_tardif"] = j["allumage"]
        return f

    def _mesure(j, k):
        m = fen[k]["modele"]
        reel = j["blocs"][k]
        if not m:
            return {"bloc": k, "reel": reel, "attendu": None, "couverture": None}
        att = m[0] + m[1] * j["dj"]
        chauff = att - 4 * (base or 0)
        cov = (att - reel) / chauff if chauff > 1 else None
        return {"bloc": k, "reel": reel, "attendu": att, "couverture": cov}
    evts = []
    for j in jours_analyse:
        if not j["evt"]:
            continue
        ks = sorted({_plage_bloc(p) for p in j["plages"]}) or (["16_20"] if j["haut"] > 0 else [])
        evts.append({"date": j["date"], "buches": j["buches"], "haut": j["haut"], "fenetres": [mesure(j, k) for k in ks]})
    mesures = [dict(mesure(j, k), date=j["date"]) for j in jours_analyse if j["buches"] > 0 for k in FENETRES]
    cov_feu = [x for x in mesures if not x.get("allumage_tardif")]
    cov_tardive = [x for x in mesures if x.get("allumage_tardif")]
    return dict(vide, n=len(B), premier=min(B), dernier=max(B), jours=jours, tranches=tr, profils=profils, fenetres=fen,
                base=base, evenements=evts, couverture_feu=cov_feu, couverture_tardive=cov_tardive, n_sans_feu=len(sans),
                n_ecartes_qualite=len(ecartes_qualite), ecartes_qualite=ecartes_qualite)

"""Référence « sans feu » de la saison et kWh évités par bûche mesurés (couche calculs, aucun HTML ; issue #15).

- reference() : kWh = a + b × DJ, régression sur les jours de la saison sans feu, sans événement, kWh connu et relève
  Hydro-Québec « R » ; repli explicite sur le modèle 2023-24 (sans les bûches) tant qu'il y a trop peu de jours ou
  une plage de degrés-jours trop étroite (seuils dans les hypothèses : ref_min_jours, ref_min_plage_dj).
- attendu()   : kWh attendus d'un jour = référence(DJ) − kWh évités par bûche (hypothèse) × bûches.
- efficacite(): kWh évités par bûche mesurés = Σ (référence(DJ) − kWh mesuré) / Σ bûches, jours de feu (relève R,
  kWh connu), avec un ordre d'incertitude (écart-type) qui combine le bruit des jours de feu et celui de la référence.
Appelé par protocole.py, qui écrit le résultat dans data/protocole.json et data/saisie_AAAA-AAAA_enrichie.csv.
"""
from calculs.horaire import TRANCHES


def _tranche(t):
    for lib, lo, hi in TRANCHES:
        if lo <= t < hi:
            return lib
    return None


def _mco(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    a = my - b * mx
    rmse = (sum((y - a - b * x) ** 2 for x, y in zip(xs, ys)) / (n - 2)) ** 0.5
    return {"a": a, "b": b, "rmse": rmse, "se_b": rmse / sxx ** 0.5, "x_moy": mx, "sxx": sxx}


def jour_reference(j):
    """Jour utilisable pour la référence : sans feu, sans événement, kWh et DJ connus, relève R (ou pas de blocs)."""
    return (j["buches"] == 0 and not j["evt"] and j["kwh"] is not None and j["dj"] is not None
            and j.get("qualite", "") in ("", "R"))


def reference(jours, H, c0, cdj):
    """jours : [{date, t, dj, kwh, buches, evt, qualite}] → référence sans feu de la saison (ou repli sur 2023-24)."""
    pts = [j for j in jours if jour_reference(j)]
    xs = [j["dj"] for j in pts]
    plage = (max(xs) - min(xs)) if xs else 0
    tr = [{"tranche": lib, "jours": sum(1 for j in pts if _tranche(j["t"]) == lib)} for lib, _, _ in TRANCHES]
    base = {"n": len(pts), "dj_min": min(xs) if xs else None, "dj_max": max(xs) if xs else None,
            "premier": min(j["date"] for j in pts) if pts else None, "dernier": max(j["date"] for j in pts) if pts else None,
            "min_jours": H["ref_min_jours"], "min_plage_dj": H["ref_min_plage_dj"], "tranches": tr,
            "modele_2023": {"a": c0, "b": cdj}}
    if len(pts) >= H["ref_min_jours"] and plage >= H["ref_min_plage_dj"]:
        m = _mco(xs, [j["kwh"] for j in pts])
        return dict(base, source="saison", **m)
    return dict(base, source="modele_2023", a=c0, b=cdj, rmse=None, se_b=None, x_moy=None, sxx=None)


def sans_feu(ref, dj):
    return ref["a"] + ref["b"] * dj


def extrapole(ref, dj):
    """DJ hors de la plage couverte par la référence de saison (le repli 2023-24 n'a pas de plage de saison)."""
    return ref["source"] == "saison" and not (ref["dj_min"] <= dj <= ref["dj_max"])


def efficacite(jours, ref, kb):
    """kWh évités par bûche mesurés sur les jours de feu de la saison (relève R, kWh connu)."""
    feu = [j for j in jours if j["buches"] > 0 and j["kwh"] is not None and j["dj"] is not None and j.get("qualite", "") in ("", "R")]
    out = {"hypothese": kb, "n": len(feu), "buches": sum(j["buches"] for j in feu), "n_evenement": sum(1 for j in feu if j["evt"]),
           "extrapoles": [j["date"] for j in feu if extrapole(ref, j["dj"])], "valeur": None, "se": None,
           "statut": "attente_feu" if not feu else ("attente_reference" if ref["source"] != "saison" else "mesure")}
    if out["statut"] != "mesure":
        return out
    n, sb = len(feu), out["buches"]
    evites = sum(sans_feu(ref, j["dj"]) - j["kwh"] for j in feu)
    xf = sum(j["dj"] for j in feu) / n
    # variance du numérateur : bruit de chaque jour de feu (≈ RMSE de la référence) + erreur de la référence au DJ moyen des jours de feu
    var = ref["rmse"] ** 2 * (n + n ** 2 * (1 / ref["n"] + (xf - ref["x_moy"]) ** 2 / ref["sxx"]))
    out.update(valeur=evites / sb, se=var ** 0.5 / sb, kwh_evites=evites, dj_moy=xf)
    return out

"""Rendu des kWh horaires en 5 blocs (export CSV Hydro-Québec) : profil, couverture par tranche, fenêtres d'événement,
calibration. Lit l'état calculé par calculs/horaire.py ; aucun calcul métier, aucune couleur."""
import html
from rendu import graphes as svg
from rendu.composants import nb, dfr
from calculs.horaire import BLOCS, LIB_BLOCS

E = html.escape
COUL_TRANCHES = ["temp_pale", "temp", "bleu_pale", "reel", "bleu_fonce", "ardoise"]


def _pc(x):
    return "—" if x is None else nb(x * 100) + " %"


def fenetres_par_jour(hz):
    """{date AAAA-MM-JJ (texte): « 6–10 h / 16–20 h » en kWh} pour le tableau du Journal."""
    return {str(j["date"]): f"{nb(j['blocs']['6_10'], 1)} / {nb(j['blocs']['16_20'], 1)}" for j in hz["jours"]}


def graphe_profils(hz, w=640, h=280):
    if not hz["profils"]:
        return ""
    libs = [LIB_BLOCS[k] for k, _, _ in BLOCS]
    ser, i = [], 0
    for p in hz["profils"]:
        if p["type"] == "sans_feu":
            c = COUL_TRANCHES[i % len(COUL_TRANCHES)]; i += 1
            ser.append({"nom": p["nom"], "valeurs": p["valeurs"], "couleur": c, "epaisseur": 2})
        else:
            ser.append({"nom": p["nom"], "valeurs": p["valeurs"], "couleur": "evt" if p["type"] == "evenement" else "buche", "epaisseur": 3})
    return svg.series(libs, ser, titre_g="kWh par heure", h=h, w=w,
                      zones=[(1, 1, "fenêtre du matin", "fond_e"), (3, 3, "fenêtre du soir", "fond_e")])


def tableau_couverture(hz):
    c = hz["cible"]
    def cel(n):
        return f"<td class=n>{n}{' ✓' if n >= c else ''}</td>"
    lignes = "".join(f"<tr><td>{E(t['tranche'])}</td>{cel(t['sans_feu'])}{cel(t['feu'])}<td class=n>{t['evenement']}</td></tr>" for t in hz["tranches"])
    return ("<table class='compact'><tr><th>Tranche (T moy.)</th><th>Sans feu</th><th>Avec feu</th><th>Événement</th></tr>" + lignes + "</table>"
            f"<p class='petit'>Jours avec kWh horaires, par tranche de température moyenne (EC). ✓ : cible de {c} jours atteinte "
            "(2 = minimum pour repérer un jour aberrant, 5 = plafond utile). Les jours d'événement n'ont pas de plafond. "
            "Les jours sans feu des tranches froides viennent des jours témoins.</p>")


def note_qualite(hz):
    """Phrase sur les jours écartés des analyses horaires parce que leur relève n'est pas « R » (vide si aucun)."""
    n = hz.get("n_ecartes_qualite", 0)
    if not n:
        return ""
    ds = ", ".join(dfr(d) for d in hz.get("ecartes_qualite", []))
    return (f"<p class='petit'>{n} jour{'s' if n > 1 else ''} écarté{'s' if n > 1 else ''} des analyses horaires : relève Hydro-Québec "
            f"moyenne, estimée ou partielle (code autre que « R ») ({E(ds)}). Ces jours restent dans les données publiées.</p>")


def section_journal(hz, ancre="horaire"):
    if not hz["n"]:
        return ""
    t = (f"<h2 id='{ancre}'>kWh horaires : 5 blocs par jour</h2>"
         f"<p>{hz['n']} jours importés de l'export horaire d'Hydro-Québec, du {dfr(hz['premier'])} au {dfr(hz['dernier'], annee=True)}.</p>")
    g = graphe_profils(hz)
    if g:
        t += g + ("<p class='petit'>Consommation moyenne par heure dans chaque bloc (médiane des jours de la tranche). Zones : fenêtres Flex D "
                  "(6–10 h, 16–20 h). Une courbe de couleur vive s'ajoute pour le dernier jour de feu ou d'événement, à comparer aux jours sans feu de la même tranche.</p>")
    t += "<h3>Couverture par tranche de température</h3>" + tableau_couverture(hz)
    t += note_qualite(hz)
    t += (f"<p class='petit'>Source : export CSV horaire de l'Espace client Hydro-Québec, agrégé en 5 blocs (0–6, 6–10, 10–16, 16–20, 20–24 h) dans "
          f"<a href='data/{E(hz['fichier'])}'>data/{E(hz['fichier'])}</a>. Le fichier horaire brut n'est pas publié.</p>")
    return t


def lignes_evenements(hz):
    """Pour le bloc Événements de l'accueil : kWh réels pendant chaque fenêtre contre l'attendu sans feu."""
    if not hz["n"]:
        return ""
    if not hz["evenements"]:
        return (f"<p class='petit'>kWh horaires importés jusqu'au {dfr(hz['dernier'])} : la consommation réelle pendant chaque fenêtre "
                "d'événement s'affichera ici, avec l'attendu sans feu.</p>")
    li = []
    for ev in hz["evenements"][-4:]:
        for f in ev["fenetres"]:
            att = f" ; sans feu ≈ {nb(f['attendu'], 1)}" if f["attendu"] is not None else ""
            cov = f" (couverture {_pc(f['couverture'])})" if f["couverture"] is not None and ev["buches"] > 0 else ""
            if f.get("allumage_tardif"):
                cov = f" (feu allumé à {E(f['allumage_tardif'])} : fenêtre écartée de la calibration)"
            li.append(f"<li><b>{dfr(ev['date'], jour=True)}</b>, {LIB_BLOCS[f['bloc']]} : {nb(f['reel'], 1)} kWh{att}{cov}</li>")
    return "<ul class='liste-evt'>" + "".join(li) + "</ul><p class='petit'>kWh réels pendant la fenêtre (export horaire HQ).</p>"


def section_calibration(hz, H):
    """Méthode : hypothèses contre mesures horaires, avec leur effectif."""
    if not hz["n"]:
        return ""
    def rap(k):
        f = hz["fenetres"][k]
        if not f["n"]:
            return "en attente"
        return f"{nb(f['rapport_med'], 2)} (de {nb(f['rapport_min'], 2)} à {nb(f['rapport_max'], 2)}, {f['n']} j)"
    covs = [x["couverture"] for x in hz["couverture_feu"] if x["couverture"] is not None]
    ev_feu = [f["couverture"] for ev in hz["evenements"] if ev["buches"] > 0 for f in ev["fenetres"] if f["couverture"] is not None and not f.get("allumage_tardif")]
    if len(ev_feu) >= hz["min_evt"]:
        st_evt = f"mesurée : médiane {_pc(sorted(ev_feu)[len(ev_feu) // 2])} ({len(ev_feu)} fenêtres)"
    elif ev_feu:
        st_evt = f"provisoire : {len(ev_feu)} fenêtre(s) sur {hz['min_evt']} requises"
    else:
        st_evt = "en attente du premier jour d'événement avec feu"
    mods = [hz["fenetres"][k]["modele"] for k in ("6_10", "16_20")]
    mod_txt = " ; ".join(f"{LIB_BLOCS[k]} : {nb(m[0], 1).replace('-', '−')} + {nb(m[1], 2).replace('-', '−')} × DJ" if m else f"{LIB_BLOCS[k]} : en attente (6 jours sans feu et 4 DJ d'écart)"
                         for k, m in zip(("6_10", "16_20"), mods))
    bs = hz["base"] or 0
    chauf_txt = " ; ".join(f"{LIB_BLOCS[k]} : {nb(m[0] - 4 * bs, 1).replace('-', '−')} + {nb(m[1], 2)} × DJ" for k, m in zip(("6_10", "16_20"), mods) if m) or "en attente"
    hyp = lambda c: f"{nb(c[0], 1).replace('-', '−')} + {nb(c[1], 2)} × DJ"
    rows = [
        ("Besoin de chauffage en fenêtre (sans la charge de base), selon les degrés-jours",
         f"6–10 h : {hyp(H['besoin_fenetre_matin'])} ; 16–20 h : {hyp(H['besoin_fenetre_soir'])} (paramètres figés, {H['besoin_fenetre_source']})",
         chauf_txt, "mesuré = bloc des jours sans feu − 4 h × charge de base ; décisions : paramètres figés, à revoir par grand froid"),
        ("Rapport fenêtre / moyenne du jour (consommation totale)", "—", f"6–10 h : {rap('6_10')} ; 16–20 h : {rap('16_20')}",
         "indicateur sur la consommation totale des jours sans feu"),
        ("Charge de base (kWh par heure, minimum horaire)", "retirée du besoin", nb(hz["base"], 2) if hz["base"] is not None else "en attente",
         f"médiane des {hz.get('n_sans_feu', 0)} jours sans feu"),
        ("kWh en fenêtre sans feu (consommation totale)", "—", mod_txt, "régression sur les jours sans feu"),
        ("Couverture de la fenêtre par le feu, jour d'événement", f"calculée : part de la chaleur du feu dans la fenêtre ({_pc(H['part_buche_dans_fenetre_matin'])} le matin, "
         f"{_pc(H['part_buche_dans_fenetre'])} le soir) contre le besoin ; un matin froid n'est pas entièrement couvert au plafond de {H['buches_max_jour']} bûches",
         st_evt, f"remplace le calcul dès {hz['min_evt']} fenêtres"),
        ("Couverture de la fenêtre, tous les jours de feu", "—", f"médiane {_pc(sorted(covs)[len(covs) // 2])} ({len(covs)} fenêtres)" if covs else
         ("aucune fenêtre mesurable" if hz.get("couverture_tardive") else "en attente du premier feu"),
         "même mesure hors événement"),
    ]
    tardives = hz.get("couverture_tardive", [])
    if tardives:
        detail = " ; ".join(f"{dfr(x['date'])}, {LIB_BLOCS[x['bloc']]} (allumé à {x['allumage_tardif']})"
                            + (f" : {_pc(x['couverture'])}" if x["couverture"] is not None else "") for x in tardives)
        rows.append(("Couverture des fenêtres avec allumage tardif, à part", "—", detail,
                     "écartée des deux mesures de couverture ci-dessus ; les fenêtres suivantes du même jour restent comptées"))
    return ("<h2 id='calibration'>Calibration par les kWh horaires</h2><table><tr><th>Paramètre</th><th>Hypothèse du modèle</th><th>Mesuré</th><th>Note</th></tr>" +
            "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in rows) + "</table>"
            "<p class='petit'>Couverture = (attendu sans feu − réel) / (attendu sans feu − charge de base × 4 h), dans la fenêtre. "
            "Les décisions (nombre de bûches, réserve) restent calculées par le modèle journalier ; ces mesures servent à vérifier la valeur de pointe "
            "et, le moment venu, les hypothèses. Source : export CSV horaire d'Hydro-Québec, 5 blocs par jour.</p>") + note_qualite(hz)

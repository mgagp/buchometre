"""Rendu de la référence sans feu de la saison et des kWh évités par bûche mesurés (calculs/efficacite.py, issue #15).
Lit l'état calculé (e["reference"], e["efficacite"]) ; aucun calcul métier, aucune couleur."""
import html
from rendu.composants import nb, dfr

E = html.escape


def _s(x, dec=1):
    """Nombre signé à la française (« − » typographique)."""
    return nb(x, dec).replace("-", "−")


def phrase_reference(ref, kb):
    """D'où viennent les kWh attendus : la référence de saison (n jours, plage de DJ) ou le repli 2023-24."""
    if not ref:
        return ""
    if ref["source"] == "saison":
        return (f"kWh attendus = référence sans feu de la saison, kWh ≈ {_s(ref['a'])} + {_s(ref['b'], 2)} × degrés-jours "
                f"(régression sur {ref['n']} jours sans feu ni événement, relève Hydro-Québec « R », du {dfr(ref['premier'])} au "
                f"{dfr(ref['dernier'])} ; degrés-jours de {_s(ref['dj_min'])} à {_s(ref['dj_max'])} ; écart-type résiduel ≈ {_s(ref['rmse'])} kWh/jour), "
                f"moins {_s(kb, 2)} kWh par bûche (hypothèse). "
                f"Un jour dont les degrés-jours sortent de cette plage est extrapolé (marqué *).")
    return (f"kWh attendus = référence provisoire : modèle 2023-24 sans les bûches (kWh ≈ {_s(ref['a'])} + {_s(ref['b'], 2)} × degrés-jours), "
            f"moins {_s(kb, 2)} kWh par bûche (hypothèse). La saison compte {ref['n']} jour{'s' if ref['n'] > 1 else ''} sans feu utilisable"
            f"{'s' if ref['n'] > 1 else ''} ; la référence de saison demande au moins {ref['min_jours']} jours couvrant {_s(ref['min_plage_dj'], 0)} degrés-jours.")


def _tranches(ref):
    t = ref.get("tranches") or []
    return ("<table class='compact'><tr><th>Tranche (T moy.)</th>" + "".join(f"<th>{E(x['tranche'])}</th>" for x in t) + "</tr>"
            "<tr><td>Jours sans feu de la référence</td>" + "".join(f"<td class=n>{x['jours']}</td>" for x in t) + "</tr></table>")


def section(e, ancre="efficacite"):
    """kWh évités par bûche : hypothèse du modèle 2023-24 et mesure de la saison, avec la référence et sa couverture."""
    ref, ef = e.get("reference"), e.get("efficacite")
    if not ref or not ef:
        return ""
    if ef["statut"] == "attente_feu":
        mes, note = "en attente du premier jour de feu", "jours de feu avec kWh connus et relève « R »"
    elif ef["statut"] == "attente_reference":
        mes, note = "en attente d'une référence sans feu de la saison", f"{ef['n']} jour(s) de feu en attente"
    else:
        mes = f"{_s(ef['valeur'])} ± {_s(ef['se'])} kWh par bûche"
        note = (f"{ef['n']} jour{'s' if ef['n'] > 1 else ''} de feu, {nb(ef['buches'])} bûches"
                + (f", dont {ef['n_evenement']} jour{'s' if ef['n_evenement'] > 1 else ''} d'événement" if ef["n_evenement"] else "")
                + " ; ± : un écart-type")
    rows = [("Hypothèse : modèle 2023-24 (régression, 102 jours)", f"{_s(ef['hypothese'], 2)} kWh par bûche",
             "sert aux décisions, aux kWh et aux $ évités ; recalage prévu à la mi-janvier"),
            ("Mesuré cette saison", mes, note)]
    t = (f"<h2 id='{ancre}'>Efficacité mesurée d'une bûche</h2>"
         "<table><tr><th></th><th>kWh évités par bûche</th><th>Note</th></tr>"
         + "".join(f"<tr><td>{E(a)}</td><td class=n>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in rows) + "</table>")
    if ef["extrapoles"] and ref["source"] == "saison":
        t += (f"<p class='alerte'>{len(ef['extrapoles'])} jour(s) de feu hors de la plage de la référence (degrés-jours de {_s(ref['dj_min'])} à "
              f"{_s(ref['dj_max'])}) : {E(', '.join(dfr(d) for d in ef['extrapoles']).rstrip('.'))}. Pour ces jours, la référence est extrapolée ; "
              "la mesure est à lire avec prudence.</p>")
    t += ("<p class='petit'>Mesuré = Σ (référence sans feu au degré-jour du jour − kWh mesuré) ÷ Σ bûches, sur les jours de feu de la saison "
          "(kWh connu, relève Hydro-Québec « R »). L'incertitude combine le bruit d'un jour à l'autre (écart-type résiduel de la référence) et "
          "l'erreur de la référence au degré-jour moyen des jours de feu. Un jour d'événement peut aussi compter d'autres effacements "
          "(appareils décalés) : ces jours sont comptés à part dans la note. " + E(phrase_reference(ref, ef["hypothese"])) + "</p>")
    t += "<h3>Jours sans feu disponibles pour la référence</h3>" + _tranches(ref)
    t += ("<p class='petit'>La référence ne couvre que les températures déjà vécues sans feu. Les jours de feu tombent surtout par temps froid : "
          "sans jour sans feu comparable, leur mesure repose sur une extrapolation. Quelques <b>jours témoins froids</b> (sous −10 °C, sans feu "
          "et sans événement, notés « témoin ») rendraient la mesure fiable ; c'est une proposition, à décider par Marc : la recommandation du jour "
          "ne les propose pas.</p>")
    return t

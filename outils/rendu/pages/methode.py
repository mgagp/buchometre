"""Méthode : modèle et incertitudes (repris de l'analyse 2023-24), historique des décisions, fonctionnement du site.
Archives : index des saisons passées."""
import html
from rendu.gabarit import page, ARCH23, DEPOT
from rendu import horaire as rh
from rendu import efficacite as ref_ef
from calculs.protocole import H
from calculs.recommandation import PLAN

E = html.escape
MARQUE_A_FAIRE = "<h2>À décider ou à faire</h2>"
MARQUE_ITER = "<h2>Propositions de la première itération (pour mémoire)</h2>"


def separer_decisions(corps):
    """decisions.html (ancien) → (historique des décisions, encadré « à faire » pour Stratégie)."""
    avant, _, reste = corps.partition(MARQUE_A_FAIRE)
    a_faire, _, iter_ = reste.partition(MARQUE_ITER)
    hist = avant + (("<h3>Propositions de la première itération (pour mémoire)</h3>" + iter_) if iter_ else "")
    encadre = ("<h2 id='a-faire'>À faire ou à décider</h2><div class='info'>" + a_faire + "</div>") if a_faire else ""
    return hist.replace("<h2", "<h3").replace("</h2>", "</h3>"), encadre


def chauffe_reference():
    """Méthode de chauffe appliquée pendant l'hiver de référence (2023-24, bûches notées), comparée au plan de feu actuel."""
    P = PLAN
    hp = lambda hm: f"{int(hm[:2])} h" + (f" {hm[3:]}" if hm[3:] != "00" else "")
    seuil = f"{P['froid_tardif']:.0f}".replace("-", "−")
    lignes = [
        ("Allumage", "vers 6 h", f"{hp(P['allumage_tot'])} (au plus tôt)", "identique"),
        ("Montée en température", "45 à 60 min", f"{P['chauffe_min']} min", "aligné le 2026-12-06"),
        ("Première charge", "3 à 5 bûches selon la grosseur", f"≈ {P['premiere_charge']} bûches", "aligné le 2026-12-06"),
        ("Recharges", "laisser descendre aux braises ardentes, en garder assez pour relancer, puis recharger",
         f"1 à {P['recharge_max']} bûches ≈ toutes les {P['recharge_min'] // 60} h", "compatible ; l'intervalle réel dépend du bois"),
        ("Fin de la chauffe", "vers 18 h–19 h (on dort mieux au frais)", f"dernière charge vers {hp(P['reduire'])}", "aligné le 2026-12-06"),
        ("Chauffe tardive", "jusque vers 21 h par grand froid",
         f"dernière charge vers {hp(P['charge_nuit'])} si le minimum prévu (nuit ou matin) est ≤ {seuil} °C",
         f"aligné le 2026-12-06 ; {seuil} °C est un repère arbitraire, ajustable"),
        ("Jour d'événement", "—", "feu entretenu jusqu'à la fin de la fenêtre", "règle du 2026-11-26, inchangée"),
    ]
    return ("<h2 id='chauffe-reference'>Méthode de chauffe de l'hiver de référence</h2>"
            "<p>Pendant l'hiver 2023-24, celui des bûches notées (102 jours mesurés), le feu a été conduit ainsi, le plus rigoureusement possible : "
            "allumage vers 6 h ; 45 à 60 min pour atteindre la température optimale ; une première charge de 3 à 5 bûches selon leur grosseur ; "
            "on laisse ensuite le bois se consumer jusqu'aux braises ardentes, en quantité suffisante pour relancer facilement, puis on recharge pour garder "
            "la température optimale ; chauffe toute la journée, arrêt vers 18 h–19 h ; jusque vers 21 h par grand froid, vers −15 °C ou plus froid.</p>"
            "<p>Le coefficient du modèle (≈ 4,9 kWh évités par bûche) a été mesuré avec cette méthode : il en inclut le démarrage et l'arrêt en soirée.</p>"
            "<table><tr><th>Étape</th><th>Hiver de référence</th><th>Plan de feu actuel (<code>plan_feu</code>)</th><th>Écart</th></tr>" +
            "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in lignes) + "</table>"
            "<p class='petit'>Depuis le 2026-12-06, le plan de feu suit cette conduite. Il ne change ni la décision ni le nombre de bûches. "
            "Le seuil de −15 °C de la chauffe tardive (minimum prévu, nuit ou matin) n'est pas une observation : c'est un repère raisonnable mais arbitraire, "
            "un paramètre ajustable (<code>PLAN[\"froid_tardif\"]</code>) à préciser avec les données horaires.</p>")


def rendre(sortie, quand, e=None):
    hist, _ = separer_decisions(sortie.get("decisions.html", ""))
    site = ("<h2 id='site'>Comment le site est construit</h2><ul>"
            "<li><b>Données</b> : <code>data/</code> (saisie, inventaire, <code>saisons.json</code>, CSV et JSON dérivés) et <code>sources/</code> (copies en lecture seule : chiffrier, météo, événements Hydro-Québec).</li>"
            "<li><b>Calculs</b> : <code>outils/calculs/</code> (modèle 2023-24, protocole et simulation, état de la saison, recommandation du jour, validation de la saisie). Aucun HTML.</li>"
            "<li><b>Rendu</b> : <code>outils/rendu/</code> (gabarit, composants, graphiques SVG, une page par module). Aucune couleur.</li>"
            "<li><b>Thème</b> : <code>theme/site.css</code> (variables de couleur, typographie). Le relooking ne touche que ce dossier.</li>"
            "<li><b>Publication</b> : GitHub Actions reconstruit et publie le site à chaque push, et chaque matin vers 5 h 45 (heure de Toronto) avec la météo, la prévision "
            "et les événements Hydro-Québec du jour. Si un téléchargement échoue, le site est construit avec les données versionnées et l'accueil le signale.</li>"
            "<li><b>Météo observée</b> : une seule source, <code>outils/calculs/meteo.py</code> : Environnement Canada, station Ste-Anne-de-Bellevue 1 "
            "(repli Montréal-Trudeau, puis Open-Meteo marqué « estimation par modèle »), moyenne = (max + min) / 2. Elle sert au modèle, aux normales, à la simulation "
            "et à l'historique. Les 30 derniers jours sont retéléchargés chaque matin (révisions acceptées) et commités dans <code>data/meteo_observee_AAAA-AAAA.csv</code>.</li>"
            "<li><b>Recommandation du jour</b> : une seule source, <code>outils/calculs/recommandation.py</code> (règle de budget, détection des creux froids), "
            "appliquée à la prévision d'Environnement Canada pour Vaudreuil-Dorion (Open-Meteo en secours). Publiée dans "
            "<a href='data/recommandation.json'>data/recommandation.json</a> et conservée chaque matin, par un commit automatique, dans "
            "<code>data/recommandations_AAAA-AAAA.csv</code>.</li>"
            "<li><b>Moment du feu</b> : <code>plan_feu()</code> (même module) donne l'heure d'allumage d'un seul feu continu, ses recharges et sa dernière charge ; il ne change ni la décision ni le nombre de bûches. "
            "L'heure du min vient de la prévision horaire d'EC (24 h), sinon d'Open-Meteo (« modèle ») ; pour les jours passés, des relevés horaires d'EC.</li>"
            "<li><b>Plan et projection</b> : le plan applique la règle de budget à la météo réelle depuis l'inventaire ; la projection part du dernier stock connu, "
            "suit la règle sur la prévision, puis applique la même règle au stock projeté sur la météo et les événements de chacun des trois derniers hivers ; "
            "la projection est la moyenne des trois trajectoires, avec leur fourchette.</li>"
            "<li><b>kWh attendus et efficacité mesurée</b> : <code>outils/calculs/efficacite.py</code> ajuste une référence sans feu de la saison "
            "(kWh = a + b × degrés-jours, jours sans feu ni événement, relève « R » ; repli sur le modèle 2023-24 tant qu'il y a trop peu de jours) ; "
            "les kWh attendus d'un jour en découlent, et les jours de feu donnent une mesure des kWh évités par bûche, à côté de l'hypothèse du modèle.</li>"
            "<li><b>kWh horaires</b> : l'export CSV horaire d'Hydro-Québec est la source normale des kWh. <code>outils/importer_horaire.py</code> l'agrège en 5 blocs par jour "
            "(0–6, 6–10, 10–16, 16–20, 20–24 h) dans <code>data/kwh_blocs_AAAA-AAAA.csv</code> ; le fichier horaire brut (numéro de contrat, horaires du ménage) n'est jamais publié. "
            "Un jour dont la relève Hydro-Québec n'est pas « R » (réelle) est conservé avec son code, mais écarté des analyses horaires.</li>"
            "<li><b>Heure d'allumage</b> : la colonne facultative <code>allumage</code> de la saisie note l'heure réelle du début du feu (HH:MM, 24 h) ; elle reste vide si l'heure est inconnue ou s'il n'y a pas de feu. Marc l'indique avec les bûches, surtout les jours d'événement Flex D. Un feu allumé après 7 h est classé à part pour la couverture de 6–10 h ; le jour reste compté pour les fenêtres qui commencent après l'allumage (un feu allumé après 16 h est de même écarté de 16–20 h). Une heure inconnue reste comptée comme avant. Cette heure ne change pas encore la recommandation quotidienne ni le plan de feu.</li>"
            "<li><b>Limite</b> : la prime d'événement réelle n'est pas encore comptée dans les $ ; la couverture de la fenêtre par le feu se mesure avec les jours d'événement (voir Calibration).</li>"
            "<li><b>Changement de saison</b> : une entrée dans <code>data/saisons.json</code> ; la saison précédente passe dans Archives.</li>"
            f"<li>Code et historique : <a href='{DEPOT}'>{DEPOT.replace('https://', '')}</a>.</li></ul>")
    boussole = (f"<p>Intention, principes de travail et décisions détaillées (contexte, options, pour et contre) : "
                f"<a href='{DEPOT}/tree/main/docs/boussole'>la boussole du projet</a>.</p>")
    cal = chauffe_reference() + (ref_ef.section(e) + rh.section_calibration(e["horaire"], H) if e else "")
    corps = (sortie.get("methode.html", "") + cal + "<h2 id='decisions'>Historique des décisions</h2>" + boussole + hist + site)
    page("methode.html", "Méthode, modèle et décisions", corps, quand,
         sous=f"<p class='sous'>Comment les chiffres sont calculés, avec leurs incertitudes. Généré le {E(quand)}.</p>", contexte="Méthode")


def archives(saisons, quand):
    items = []
    for s in saisons:
        lien = ARCH23 + "index.html" if s["type"] == "chiffrier" else f"archives/{s['id']}/index.html"
        items.append(f"<a class='carte carte-saison' href='{lien}'><div class='v'>{E(s['titre'])}</div><div class='l'>{E(s.get('resume', ''))}</div></a>")
    corps = ("<div class='cartes'>" + "".join(items) + "</div>"
             "<p class='petit'>La saison en cours est à l'accueil. À la fin d'une saison, il suffit de déclarer la suivante dans <code>data/saisons.json</code> : "
             "la saison terminée apparaît ici avec son tableau de bord figé (bilan réel contre plan).</p>")
    page("archives/index.html", "Archives", corps, quand, sous="<p class='sous'>Les saisons passées et leur analyse.</p>", contexte="Archives")

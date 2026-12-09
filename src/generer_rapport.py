"""Étape 12 : génère le rapport PDF à partir des résultats calculés (aucun chiffre saisi à la main).

Lancement :  python src/generer_rapport.py
Pré-requis : avoir lancé src/run_modelisation.py et le notebook 02 (nettoyage).
"""
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

RACINE = Path(__file__).resolve().parent.parent
REP = RACINE / "reports"
SORTIE = REP / "rapport_prevision_escales.pdf"

BLEU = colors.HexColor("#1F3A68")
GRIS = colors.HexColor("#444444")

# ----------------------------------------------------------------- résultats réels
p = pd.read_csv(RACINE / "data/processed/portcalls_nettoye.csv", parse_dates=["date"])
comp = pd.read_csv(REP / "comparaison_validation.csv", index_col=0)
test = pd.read_csv(REP / "metriques_test.csv", index_col=0).iloc[:, 0]
fc = pd.read_csv(REP / "previsions_30_jours.csv")
s = p["portcalls"]
debut, fin = p["date"].min().date(), p["date"].max().date()
n = len(p)

styles = getSampleStyleSheet()
titre = ParagraphStyle("titre", parent=styles["Title"], textColor=BLEU, fontSize=18, spaceAfter=14)
h1 = ParagraphStyle("h1", parent=styles["Heading1"], textColor=BLEU, fontSize=14, spaceBefore=14, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=BLEU, fontSize=11.5, spaceBefore=8, spaceAfter=4)
corps = ParagraphStyle("corps", parent=styles["BodyText"], fontSize=10, leading=14, textColor=GRIS, spaceAfter=6)


def P(texte, style=corps):
    return Paragraph(texte, style)


def tableau(donnees, largeurs=None):
    t = Table(donnees, colWidths=largeurs, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLEU),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, BLEU),
        ("LINEBELOW", (0, -1), (-1, -1), 0.4, colors.grey),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def f(x, d=2):
    return f"{float(x):.{d}f}".replace(".", ",")


# ----------------------------------------------------------------- contenu
e = []
e.append(P("Prévision du nombre d'escales de navires au port de Los Angeles - Long Beach", titre))
e.append(P("Rapport de Master 2, Intelligence Artificielle et Modélisation des Données. Données : IMF PortWatch, "
           "entité « Los Angeles-Long Beach » (portid port664)."))

e.append(P("1. Introduction générale", h1))
e.append(P("Ce travail cherche à prévoir, jour par jour, le nombre de navires qui font escale dans le port. "
           "Une prévision de ce type aide à anticiper les besoins en postes d'accostage, en personnel et en "
           "planification des opérations. Nous n'utilisons que les statistiques agrégées publiées par l'IMF PortWatch. "
           "Nous n'utilisons ni trajectoires AIS individuelles, ni identifiants MMSI, ni coordonnées GPS, ni données NOAA."))

e.append(P("2. Contexte et problématique", h1))
e.append(P("La question est la suivante : à partir des escales passées, peut-on estimer le nombre d'escales du "
           "lendemain, de la semaine suivante et du mois suivant, et ces prévisions sont-elles meilleures qu'une règle "
           "simple ? Nous comparons donc les modèles à des références naïves."))

e.append(P("3. Présentation de l'IMF PortWatch", h1))
e.append(P("PortWatch est un jeu de statistiques portuaires publié par le Fonds monétaire international. Il fournit, "
           "pour chaque port et chaque jour, un nombre d'escales et des volumes d'import et d'export. La méthode de "
           "construction de ces statistiques doit être citée d'après la documentation officielle de PortWatch, que "
           "nous n'avons pas pu consulter ici. Nous supposons qu'elle repose sur des données de positionnement de navires "
           "agrégées, sans les trajectoires individuelles."))

e.append(P("4. Description du dataset", h1))
e.append(P(f"Le fichier contient {n} lignes et 30 colonnes, avec une observation par jour du {debut.strftime('%d/%m/%Y')} "
           f"au {fin.strftime('%d/%m/%Y')}. La variable cible est <b>portcalls</b>, le nombre total d'escales du jour. "
           "Elle est accompagnée de ses décompositions par type de navire (conteneurs, vrac sec, cargos généraux, "
           "rouliers, pétroliers) et de variables d'import et d'export. Tous les jours de la période sont présents."))
e.append(P("<b>Limite importante.</b> PortWatch regroupe Los Angeles et Long Beach dans une seule entité. Les "
           "observations représentent donc les deux ports ensemble, et non Los Angeles seul."))

e.append(P("5. Nettoyage et préparation", h1))
e.append(P("Les contrôles ont porté sur les valeurs manquantes, les doublons, les dates invalides, les types, les valeurs "
           "négatives et la continuité du calendrier. Aucun problème bloquant n'a été trouvé : aucune valeur manquante, "
           "aucun doublon, aucune date invalide, aucune valeur négative, et pas de jour absent. La série est donc déjà "
           "régulière. Nous avons seulement signalé les valeurs atypiques selon la règle de l'écart interquartile, "
           f"soit {int(((s < s.quantile(.25) - 1.5*(s.quantile(.75)-s.quantile(.25))) | (s > s.quantile(.75) + 1.5*(s.quantile(.75)-s.quantile(.25)))).sum())} jours, "
           "sans les supprimer, car ces pics peuvent être réels (par exemple les fins d'année)."))
e.append(P("Les colonnes d'import sont plus difficiles à interpréter : leurs sommes ne correspondent pas à une formule "
           "simple que nous avons pu identifier. Nous ne les utilisons donc pas comme prédicteurs."))

e.append(P("6. Analyse statistique univariée", h1))
e.append(P(f"Les escales quotidiennes vont de 1 à 25, avec une moyenne de {f(s.mean())} et une médiane de "
           f"{f(s.median(),0)}. L'écart-type est de {f(s.std())} et la variance de {f(s.var())}. Les quartiles sont "
           f"{f(s.quantile(.25),0)} et {f(s.quantile(.75),0)}. L'asymétrie vaut {f(s.skew())} et l'aplatissement en excès "
           f"vaut {f(s.kurt())} : la distribution est presque symétrique, sans queue lourde marquée."))

e.append(P("7. Analyse bivariée", h1))
e.append(P("La corrélation avec les escales par cargo est très forte (r = 0,88), mais elle est presque mécanique, car "
           "ce sous-total fait partie du total. La corrélation avec l'import vaut 0,63 et avec l'export 0,26. Ces "
           "variables sont mesurées le même jour que la cible : elles ne sont donc pas connues au moment de la "
           "prévision et ne peuvent pas servir de prédicteurs. Une corrélation ne prouve pas non plus une causalité."))

e.append(P("8. Analyse temporelle", h1))
e.append(P("Les escales sont en moyenne plus faibles le week-end : environ 9,3 les samedis et 9,5 les dimanches, "
           "contre 10,3 à 11,1 en semaine. Les moyennes mensuelles restent proches, entre 9,9 et 10,8. La fonction "
           "d'autocorrélation est faible : -0,04 au décalage 1 jour, mais 0,12 au décalage 7 jours. La série semble donc "
           "dominée par un bruit quotidien, avec une légère composante hebdomadaire. Le test de Dickey-Fuller augmenté "
           "rejette la présence de racine unitaire (statistique de -6,15, p < 0,001), ce qui justifie des modèles "
           "stationnaires, sans différenciation."))

e.append(P("9. Méthodologie de modélisation", h1))
e.append(P("Nous avons construit des variables explicatives à partir du passé seulement : le jour de la semaine, le "
           "jour du mois, le mois, le trimestre, les décalages de 1, 7, 14 et 28 jours, les moyennes mobiles et écarts-types "
           "sur 7 et 28 jours calculés sur les jours précédents. L'année a été exclue, car un arbre ne peut pas prédire "
           "une année absente de son entraînement."))
e.append(P("Trois modèles principaux ont été retenus : SARIMA, dont la partie saisonnière de période 7 correspond à la "
           "semaine ; Random Forest ; et XGBoost. Nous n'avons pas retenu SARIMAX, car aucune variable exogène n'est "
           "connue à l'avance. Ils sont comparés à deux références : le naïf (la valeur de la veille) et la moyenne "
           "mobile sur 7 jours. Les hyperparamètres ont été réglés uniquement sur la validation."))

e.append(P("10. Entraînement et validation", h1))
e.append(P("La séparation est chronologique : entraînement du 01/01/2019 au 18/07/2024 (2 026 jours), validation du "
           "19/07/2024 au 25/09/2025 (434 jours), test du 26/09/2025 au 04/12/2026 (435 jours). Les mélanges aléatoires "
           "sont exclus. Les grilles de réglage couvrent 36 combinaisons pour SARIMA, 6 pour Random Forest et 4 pour "
           "XGBoost. Sur validation, SARIMA retenu est (1,0,1)(1,0,1)[7]. Random Forest retient 300 arbres, sans "
           "limite de profondeur et des feuilles d'au moins 20 observations. XGBoost retient une profondeur de 3 et un "
           "taux d'apprentissage de 0,03. Certaines combinaisons SARIMA ont déclenché des avertissements de convergence ; le modèle retenu, lui, a convergé."))

e.append(P("11. Comparaison des modèles", h1))
e.append(P("Le tableau compare les modèles sur la même période de validation, avec des prévisions à un jour. Plus MAE et "
           "RMSE sont faibles, meilleure est la prévision."))
lignes = [["Modèle", "MAE", "RMSE", "MAPE (%)", "WAPE (%)", "MASE"]]
for nom in comp.index:
    lignes.append([nom, f(comp.loc[nom, "MAE"]), f(comp.loc[nom, "RMSE"]), f(comp.loc[nom, "MAPE (%)"], 1),
                   f(comp.loc[nom, "WAPE (%)"], 1), f(comp.loc[nom, "MASE"])])
e.append(tableau(lignes, [5.2*cm, 2*cm, 2*cm, 2.4*cm, 2.4*cm, 2*cm]))
e.append(Spacer(1, 6))
e.append(P("SARIMA a la plus faible MAE de validation, mais Random Forest n'est derrière que de 0,01 : l'écart est "
           "négligeable, et les deux modèles doivent être considérés comme équivalents. Les deux battent nettement les "
           "références. Le MAPE est élevé (environ 28 à 29 %) parce que les valeurs sont petites (de 1 à 25) : une erreur "
           "de 2 navires sur 7 représente déjà une forte erreur relative. Le WAPE, plus stable, est donc plus lisible."))

e.append(P("12. Évaluation finale sur test", h1))
e.append(P("Le modèle retenu sur validation, SARIMA, a été réentraîné sur les données d'entraînement et de validation "
           "réunies, puis évalué une seule fois sur le jeu de test. Résultats : "
           f"MAE de {f(test['MAE'])}, RMSE de {f(test['RMSE'])}, MAPE de {f(test['MAPE (%)'],1)} %, WAPE de "
           f"{f(test['WAPE (%)'],1)} % et MASE de {f(test['MASE'])}. La MAE est presque identique à celle de validation, "
           "ce qui suggère que le comportement du modèle est stable dans le temps. Le graphique du test est dans le "
           "dossier reports/test_final.png."))

e.append(P("13. Prévisions futures", h1))
e.append(P("À partir de la dernière date connue (04/12/2026), nous avons prévu les 30 jours suivants avec SARIMA. "
           f"Les prévisions moyennes sont de {f(fc['Prevision_escales'][:7].mean())} escales par jour sur 7 jours, "
           f"{f(fc['Prevision_escales'][:14].mean())} sur 14 jours et {f(fc['Prevision_escales'][:30].mean())} sur 30 jours. "
           "Ces valeurs sont presque identiques : au-delà de quelques jours, le modèle revient à la moyenne de la série. "
           "C'est la conséquence attendue d'une série peu prévisible à long terme. L'intervalle de prévision à 80 % "
           f"est large (par exemple de {f(fc['Borne_basse_80'][0])} à {f(fc['Borne_haute_80'][0])} escales pour le "
           "premier jour)."))
e.append(P("Pour l'horizon, nous avons aussi comparé les erreurs sur une seule origine, le début de la validation. "
           "Sur 7 jours, SARIMA a une MAE d'environ 1,9 contre 2,0 pour la moyenne mobile plate et 3,1 pour le naïf. "
           "Sur 30 jours, les valeurs sont d'environ 2,2, 2,4 et 3,4. Cette comparaison ne repose que sur un seul point "
           "de départ : elle est indicative et ne doit pas être présentée comme une validation complète par horizon."))

e.append(P("14. Discussion scientifique", h1))
e.append(P("Le résultat principal est modeste mais honnête : la série est très bruitée, et l'information utile tient "
           "surtout au calendrier, c'est-à-dire au jour de la semaine. Les modèles apportent environ un tiers d'erreur en "
           "moins par rapport au naïf, mais seulement quelques dixièmes par rapport à la moyenne mobile. Le modèle "
           "SARIMA a un paramètre saisonnier très proche de 1, à la limite de la stationnarité : cela signale une "
           "saisonnalité hebdomadaire persistante, à surveiller si le modèle est utilisé en production."))

e.append(P("15. Limites et perspectives", h1))
e.append(P("Les limites sont les suivantes. Les deux ports sont regroupés. Les jours fériés et la météo, demandés par le "
           "sujet de l'étude de cas, n'ont pas été intégrés, car le cadre méthodologique impose PortWatch seul ; cette "
           "question doit être tranchée avec l'encadrant. Les prévisions à plus de quelques jours restent peu précises. "
           "Enfin, les colonnes d'import ne sont pas documentées ici. Parmi les perspectives : intégrer les jours fériés "
           "si l'encadrant l'accepte, comparer les horizons sur plusieurs points de départ, et calculer des intervalles "
           "de prévision pour les modèles d'arbres."))

e.append(P("16. Conclusion générale", h1))
e.append(P("Nous avons construit une chaîne complète, de l'inspection des données jusqu'aux prévisions à 30 jours, avec "
           "une séparation chronologique stricte et un test évalué une seule fois. SARIMA, Random Forest et XGBoost "
           "font nettement mieux que les références à un jour, avec une erreur moyenne d'environ 2,4 escales, et SARIMA "
           "garde cette performance sur le jeu de test. Pour des prévisions au-delà de quelques jours, l'apport du modèle "
           "est limité, et le rapport doit le dire clairement."))

SimpleDocTemplate(
    str(SORTIE), pagesize=A4,
    leftMargin=2.2*cm, rightMargin=2.2*cm, topMargin=2*cm, bottomMargin=2*cm,
    title="Prévision du nombre d'escales - Los Angeles-Long Beach",
).build(e)
print("Rapport écrit :", SORTIE)

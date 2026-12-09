"""Tableau de bord : prévision des escales au port de Los Angeles - Long Beach.

Lancement (depuis la racine du projet) :
    streamlit run app.py

Organisation :
- ce fichier ne contient que la mise en page (onglets, colonnes, textes) ;
- les calculs sont dans dashboard/donnees.py et dashboard/modele.py ;
- les graphiques dans dashboard/graphiques.py, l'apparence dans dashboard/theme.py.

Données lues :
- data/processed/portcalls_nettoye.csv   (sortie du nettoyage, notebook section 2) ;
- reports/tableaux/*.csv et resume_resultats.json (sorties de src/run_modelisation.py).
Le tableau de bord ne choisit aucun modèle : il réutilise le SARIMA retenu sur la validation.
"""
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard import donnees as D
from dashboard import graphiques as G
from dashboard import modele as M
from dashboard.theme import CSS, carte_kpi, delta_html, enregistrer_gabarit_plotly

RACINE = Path(__file__).resolve().parent
CHEMINS = D.chemins(RACINE)

st.set_page_config(page_title="Escales · Los Angeles–Long Beach", page_icon="⚓", layout="wide",
                   initial_sidebar_state="expanded")
enregistrer_gabarit_plotly()
st.markdown(CSS, unsafe_allow_html=True)
CONFIG_GRAPHIQUE = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def afficher(fig):
    st.plotly_chart(fig, use_container_width=True, theme=None, config=CONFIG_GRAPHIQUE)


def html(contenu):
    st.markdown(contenu, unsafe_allow_html=True)


def nombre(x, d=1):
    """Format français : virgule décimale, espace pour les milliers."""
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


# =================================================================== chargement (mis en cache)
if not CHEMINS["nettoye"].exists():
    st.error("Fichier `data/processed/portcalls_nettoye.csv` introuvable. "
             "Exécutez d'abord la section nettoyage du notebook.")
    st.stop()


@st.cache_data(show_spinner=False)
def charger(_horodatage):
    # _horodatage : la date du fichier invalide le cache quand les données changent.
    return D.charger_serie(CHEMINS["nettoye"]), D.charger_resultats(CHEMINS["tableaux"])


@st.cache_resource(show_spinner=False)
def modele_complet(_horodatage, ordre, saison):
    """SARIMA ré-estimé sur toute la série (pour prévoir à partir de la dernière date)."""
    df, _ = charger(_horodatage)
    return M.ajuster(df[D.CIBLE], ordre, saison)


@st.cache_data(show_spinner=False)
def controle(_horodatage, ordre, saison):
    df, _ = charger(_horodatage)
    return M.controle_test(df[D.CIBLE], ordre, saison)


horodatage = CHEMINS["nettoye"].stat().st_mtime
df, R = charger(horodatage)
serie = df[D.CIBLE]
ORDRE, SAISON = M.ordres_retenus(R["grille_sarima"])

# =================================================================== barre latérale
with st.sidebar:
    html('<div class="side-titre">⚓ Pilotage des escales</div>'
         '<div class="side-petit">Los Angeles – Long Beach · IMF PortWatch</div>')
    st.divider()
    horizon = st.select_slider("Horizon de prévision", options=[7, 14, 21, 30], value=14,
                               format_func=lambda j: f"{j} jours")
    niveau = st.radio("Intervalle de prévision", [0.80, 0.95], horizontal=True,
                      format_func=lambda n: f"{int(n * 100)} %",
                      help="Plage dans laquelle l'escale réelle devrait tomber avec cette probabilité "
                           "(hypothèse d'erreurs gaussiennes).")
    centile = st.select_slider("Seuil « forte affluence »", options=[80, 85, 90, 95], value=90,
                               format_func=lambda c: f"{c}e centile",
                               help="Un jour dépasse le seuil si son nombre d'escales est supérieur à "
                                    "ce centile de tout l'historique.")
    jours_hist = st.slider("Historique affiché avec la prévision", 30, 365, 90, step=15, format="%d j")
    st.divider()
    with st.spinner("Estimation du SARIMA…"):
        res = modele_complet(horodatage, ORDRE, SAISON)
    html(f'<div class="side-petit">Modèle : <b>SARIMA{ORDRE}×{SAISON}</b><br>'
         f'Données jusqu\'au <b>{serie.dropna().index.max():%d/%m/%Y}</b><br>'
         f'Fichier daté du {D.date_fichier(CHEMINS["brut"]):%d/%m/%Y}</div>')

# =================================================================== calculs partagés
ind = D.indicateurs_recents(serie)
seuil_haut = float(serie.quantile(centile / 100))
seuil_bas = ind["p10"]
prev = M.prevoir(res, horizon=horizon, niveau=niveau)
# Niveau attendu : la prévision centrale d'abord, puis la borne haute (affluence « possible »).
prev["niveau"] = ["Affluence possible" if (n == "Normale" and h >= seuil_haut) else n
                  for n, h in zip((D.niveau_charge(p, seuil_bas, seuil_haut) for p in prev["prevision"]), prev["haut"])]
# Un jour est « à risque » si la borne haute de l'intervalle dépasse le seuil : on ne peut pas l'exclure.
jours_risque = prev[prev["haut"] >= seuil_haut]
qualite = D.controles_qualite(df)
test = R["test"].set_index("Modèle").iloc[0] if R["test"] is not None else None
comp = R["comparaison"]
mae_naif_val = comp.set_index("Modèle").loc["Naïf (J-1)", "MAE"] if comp is not None else None

# =================================================================== en-tête
html(f"""
<div class="hero">
  <h1>Prévision des escales · Los Angeles – Long Beach</h1>
  <p>Combien de navires arriveront dans les prochains jours, avec quelle incertitude, et quand faut-il renforcer les équipes ?</p>
  <div class="badges">
    <span class="badge accent">Dernière donnée : {D.date_fr(ind['derniere_date'], 'moyenne')}</span>
    <span class="badge">{qualite['jours_observes']:,} jours analysés (2019 → 2026)</span>
    <span class="badge">Modèle : SARIMA saisonnier hebdomadaire</span>
    <span class="badge">Source : IMF PortWatch (port664)</span>
  </div>
</div>""".replace(",", " "))

onglets = st.tabs(["🧭 Synthèse", "📈 Prévisions", "🚢 Activité & saisonnalité",
                   "🧪 Performance du modèle", "🗂️ Qualité des données", "📘 Méthode & sources"])

# =================================================================== 1. SYNTHÈSE
with onglets[0]:
    j1 = prev.iloc[0]
    moy_h = prev["prevision"].mean()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        html(carte_kpi(f"Prévision {D.date_fr(j1.name)}", nombre(j1['prevision']), "escales",
                       f"intervalle {int(niveau*100)} % : {nombre(j1['bas'])} – {nombre(j1['haut'])}",
                       "Dimensionner les équipes du lendemain", "orange"))
    with c2:
        ecart = 100 * (moy_h - ind["moyenne_historique"]) / ind["moyenne_historique"]
        html(carte_kpi(f"Moyenne prévue sur {horizon} j", nombre(moy_h), "/ jour",
                       f"{delta_html(ecart)} vs moyenne historique ({nombre(ind['moyenne_historique'])})",
                       "Planifier postes à quai et pilotage"))
    with c3:
        html(carte_kpi("Jours à risque d'affluence", f"{len(jours_risque)}", f"/ {horizon} j",
                       f"borne haute ≥ {seuil_haut:.0f} escales ({centile}e centile)",
                       "Prévoir des renforts ces jours-là", "brique" if len(jours_risque) else ""))
    with c4:
        html(carte_kpi("Activité des 7 derniers jours", nombre(ind['moy7']), "/ jour",
                       f"{delta_html(ind['var_7_vs_28'])} vs 28 derniers jours ({nombre(ind['moy28'])})",
                       "Détecter un ralentissement ou une reprise", "or"))
    st.write("")
    c5, c6, c7, c8 = st.columns(4)
    with c5:
        if test is not None:
            gain = 100 * (1 - test["MASE"])
            html(carte_kpi("Erreur moyenne du modèle (test)", nombre(test['MAE'], 2), "escales",
                           f"MASE {nombre(test['MASE'], 2)} : {gain:.0f} % d'erreur en moins que le naïf",
                           "Niveau de confiance à accorder aux prévisions"))
    with c6:
        html(carte_kpi("Tendance annuelle (28 j)", nombre(ind['moy28']), "/ jour",
                       f"{delta_html(ind['var_an'])} vs même période l'an dernier ({nombre(ind['moy28_an_dernier'])})",
                       "Suivre la dynamique du trafic", "or"))
    with c7:
        html(carte_kpi("Dernier jour observé", f"{ind['dernier_jour']:.0f}", "escales",
                       f"{D.date_fr(ind['derniere_date'], 'longue')} · niveau "
                       f"« {D.niveau_charge(ind['dernier_jour'], seuil_bas, seuil_haut).lower()} »",
                       "Contrôle de la donnée la plus récente"))
    with c8:
        html(carte_kpi("Complétude des données", f"{100*qualite['jours_observes']/qualite['jours_attendus']:.0f}", "%",
                       f"{qualite['jours_manquants']} jour manquant · {qualite['incoherences_total']} incohérence",
                       "Fiabilité de la source", "orange"))

    st.write("")
    gauche, droite = st.columns([2.2, 1])
    with gauche:
        html('<div class="section-titre">Les prochains jours en un coup d\'œil</div>'
             '<div class="section-sous">Trait noir : réel · vert : tendance 7 j · orange : prévision et son intervalle · '
             'zone rouge : forte affluence</div>')
        afficher(G.figure_prevision(serie, prev, seuil_haut, seuil_bas, jours_historique=jours_hist, niveau=niveau))
    with droite:
        html('<div class="section-titre">Lecture rapide</div><div class="section-sous">Générée à partir des chiffres ci-contre</div>')
        jour_max = prev["prevision"].idxmax()
        messages = [
            f"<b>Pic attendu</b> le {D.date_fr(jour_max, 'longue')} avec environ <b>{nombre(prev.loc[jour_max, 'prevision'])}</b> escales.",
            f"Le modèle reproduit le <b>cycle hebdomadaire</b> : le jour le plus chargé en moyenne est "
            f"le <b>{D.profil_hebdomadaire(serie)['moyenne'].idxmax().lower()}</b>.",
        ]
        if len(jours_risque):
            liste = ", ".join(D.date_fr(d) for d in jours_risque.index[:6])
            messages.append(f"<b>{len(jours_risque)} jour(s)</b> où l'affluence ne peut pas être exclue : {liste}"
                            f"{'…' if len(jours_risque) > 6 else ''}.")
        else:
            messages.append("Aucun jour de l'horizon n'atteint le seuil de forte affluence, même en borne haute.")
        tendance = "en baisse" if ind["var_7_vs_28"] < -5 else "en hausse" if ind["var_7_vs_28"] > 5 else "stable"
        messages.append(f"Activité récente <b>{tendance}</b> ({ind['var_7_vs_28']:+.1f} % sur 7 j vs 28 j).")
        messages.append(f"Incertitude : une prévision se trompe en moyenne de <b>±{nombre(test['MAE'], 1)} escales</b> "
                        f"par jour. À utiliser comme <b>ordre de grandeur</b>, pas comme chiffre exact.")
        html("".join(f'<div class="encart {"alerte" if "jour(s)" in m else "info" if "Incertitude" in m else ""}">{m}</div>'
                     for m in messages))

# =================================================================== 2. PRÉVISIONS
with onglets[1]:
    html(f'<div class="section-titre">Prévision journalière sur {horizon} jours</div>'
         f'<div class="section-sous">SARIMA{ORDRE}×{SAISON} ré-estimé sur les {qualite["jours_observes"]} jours disponibles. '
         f'Barres colorées selon le niveau attendu ; traits fins = intervalle {int(niveau*100)} %.</div>')
    afficher(G.figure_calendrier_prevision(prev, seuil_haut, seuil_bas))
    html(f'<div class="encart info">🟥 rouge : la borne haute dépasse le seuil d\'affluence ({seuil_haut:.0f}) · '
         f'🟧 orange : prévision proche du seuil · 🟩 vert : activité normale · ⬜ gris : activité faible (≤ {seuil_bas:.0f}).</div>')
    t1, t2 = st.columns([1.4, 1])
    with t1:
        tableau = prev.copy()
        tableau.index = [D.date_fr(d) + f"/{d.year}" for d in tableau.index]
        tableau = tableau.rename(columns={"prevision": "Prévision", "bas": f"Borne basse {int(niveau*100)} %",
                                          "haut": f"Borne haute {int(niveau*100)} %", "niveau": "Niveau attendu"})
        st.dataframe(tableau.style.format(precision=1, decimal=",")
                     .background_gradient(subset=["Prévision"], cmap="YlOrBr"),
                     use_container_width=True, height=min(35 * (horizon + 1) + 3, 560))
    with t2:
        html('<div class="section-titre">Comment lire ces chiffres</div>')
        html(f"""<div class="encart">
        <b>Prévision</b> : nombre d'escales le plus probable (moyenne du modèle). Une valeur décimale
        comme {nombre(prev['prevision'].iloc[0])} signifie « environ {round(prev['prevision'].iloc[0])} navires ».</div>
        <div class="encart"><b>Intervalle {int(niveau*100)} %</b> : si le modèle est bien calibré,
        environ {int(niveau*100)} jours sur 100 tombent dans cette plage. Il s'élargit avec l'horizon
        car l'incertitude s'accumule.</div>
        <div class="encart alerte"><b>Limite</b> : au-delà de quelques jours, la prévision converge vers
        le profil hebdomadaire moyen. Elle ne voit pas les chocs (grève, congestion, fermeture).</div>""")
        export = prev.round(2).reset_index()
        export["date"] = export["date"].dt.date
        st.download_button("⬇️ Télécharger la prévision (CSV)", export.to_csv(index=False, sep=";", decimal=",")
                           .encode("utf-8-sig"), file_name=f"prevision_escales_{horizon}j.csv",
                           mime="text/csv", use_container_width=True)

# =================================================================== 3. ACTIVITÉ
with onglets[2]:
    html('<div class="section-titre">Historique complet des escales</div>'
         '<div class="section-sous">Utilisez les boutons ou le curseur pour zoomer. Les points orange sont des '
         'valeurs atypiques (règle IQR) : signalées mais <b>conservées</b>, car elles sont plausibles.</div>')
    afficher(G.figure_historique(serie, df.get("aberrant_iqr")))

    a1, a2 = st.columns(2)
    with a1:
        html('<div class="section-titre">Cycle hebdomadaire</div>'
             '<div class="section-sous">Moyenne par jour · trait = 50 % central des jours (Q1–Q3)</div>')
        afficher(G.figure_profil_hebdo(D.profil_hebdomadaire(serie)))
    with a2:
        html('<div class="section-titre">Moyenne par année</div>'
             f'<div class="section-sous">Escales par jour · moyenne générale {nombre(ind["moyenne_historique"], 2)} · '
             'orange : année incomplète</div>')
        afficher(G.figure_annuelle(D.bilan_annuel(df)))

    html('<div class="section-titre">Composition du trafic par type de navire</div>')
    en_parts = st.toggle("Afficher en parts (%)", value=False)
    afficher(G.figure_composition(D.composition_mensuelle(df).iloc[:-1] if df.index.max().day < 28
                                  else D.composition_mensuelle(df), normaliser=en_parts))
    html('<div class="encart">Les porte-conteneurs représentent la moitié des escales. '
         'Le dernier mois, incomplet, est retiré du graphique pour ne pas fausser la lecture.</div>')

    b1, b2 = st.columns([1.2, 1])
    with b1:
        html('<div class="section-titre">Saisonnalité mois × jour de la semaine</div>'
             '<div class="section-sous">Moyenne des escales sur 2019–2026</div>')
        afficher(G.figure_heatmap(D.matrice_mois_jour(serie)))
    with b2:
        if R["correlations"] is not None:
            html('<div class="section-titre">Variables liées aux escales</div>'
                 '<div class="section-sous">Corrélations mesurées le même jour</div>')
            afficher(G.figure_correlations(R["correlations"]))
            html('<div class="encart alerte">Ces variables sont observées <b>le même jour</b> que la cible : '
                 'elles ne sont pas connues au moment de prévoir. Elles servent à comprendre, '
                 '<b>pas à prédire</b> (sinon fuite de données).</div>')
    html('<div class="section-titre">Volumes importés et exportés</div>'
         '<div class="section-sous">Estimations PortWatch, en millions de tonnes par mois</div>')
    afficher(G.figure_import_export(df.iloc[:-(df.index.max().day)] if df.index.max().day < 28 else df))

# =================================================================== 4. PERFORMANCE
with onglets[3]:
    if comp is not None:
        html('<div class="section-titre">Comparaison des modèles sur la validation</div>'
             '<div class="section-sous">Mêmes jours pour tous les modèles · gris : références simples · '
             'orange : modèle retenu</div>')
        p1, p2 = st.columns([1.3, 1])
        with p1:
            metrique = st.segmented_control("Métrique", ["MAE", "RMSE", "WAPE (%)", "MASE", "MAPE (%)"],
                                            default="MAE")
            afficher(G.figure_comparaison(comp, metrique or "MAE",
                                          R["resume"]["modele_retenu"] if R["resume"] else "SARIMA"))
        with p2:
            st.dataframe(comp.set_index("Modèle").style.format(precision=3, decimal=",")
                         .highlight_min(color="#F7D9BC", axis=0), use_container_width=True)
            html("""<div class="encart"><b>MAE</b> : erreur moyenne en escales. <b>RMSE</b> : pénalise les grosses erreurs.
            <b>WAPE</b> : erreur totale / volume total. <b>MASE</b> &lt; 1 : meilleur que « demain = aujourd'hui ».
            <b>MAPE</b> : sensible aux jours à faible trafic, à lire avec prudence.</div>
            <div class="encart info">SARIMA, régression linéaire et Random Forest sont <b>à égalité pratique</b>
            (écart de MAE ≈ 0,01 escale). SARIMA est retenu car il a la plus faible MAE, reste interprétable
            et fournit un intervalle de prévision.</div>""")

    html('<div class="section-titre">Test final : une seule évaluation, sur des jours jamais vus</div>')
    with st.spinner("Reproduction du test…"):
        ctrl = controle(horodatage, ORDRE, SAISON)
    erreurs = (ctrl["observe"] - ctrl["prevu"]).abs()
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        html(carte_kpi("MAE test", nombre(erreurs.mean(), 2), "escales",
                       f"référence naïve : {nombre((ctrl['observe'] - ctrl['naif']).abs().mean(), 2)}", couleur="orange"))
    with k2:
        html(carte_kpi("RMSE test", nombre(((ctrl['observe'] - ctrl['prevu']) ** 2).mean() ** .5, 2), "escales",
                       "erreur quadratique moyenne"))
    with k3:
        html(carte_kpi("Jours à ±2 escales près", f"{100*(erreurs <= 2).mean():.0f}", "%",
                       f"sur {len(ctrl)} jours de test", couleur="or"))
    with k4:
        html(carte_kpi("Période de test", f"{len(ctrl)}", "jours",
                       f"{ctrl.index.min():%d/%m/%Y} → {ctrl.index.max():%d/%m/%Y}"))
    st.write("")
    vue = st.segmented_control("Période affichée", ["90 derniers jours", "Tout le test"], default="90 derniers jours")
    afficher(G.figure_test(ctrl, 90 if vue != "Tout le test" else None))
    if test is not None and abs(test["MAE"] - erreurs.mean()) < 1e-3:
        st.caption(f"✓ Contrôle : la MAE recalculée ({nombre(erreurs.mean(), 4)}) est identique à celle du rapport "
                   f"({nombre(test['MAE'], 4)}). Le tableau de bord reproduit exactement l'évaluation du projet.")

    q1, q2, q3 = st.columns(3)
    with q1:
        html('<div class="section-titre">Distribution des erreurs</div>')
        afficher(G.figure_residus(ctrl))
    with q2:
        if R["horizon"] is not None:
            html('<div class="section-titre">Erreur selon l\'horizon</div>')
            afficher(G.figure_horizon(R["horizon"]))
    with q3:
        if R["validation_croisee"] is not None:
            html('<div class="section-titre">Stabilité (validation croisée)</div>'
                 '<div class="section-sous">L\'entraînement s\'allonge à chaque bloc</div>')
            afficher(G.figure_validation_croisee(R["validation_croisee"]))
    with st.expander("Grilles d'hyperparamètres testées (réglage sur la validation uniquement)"):
        g1, g2, g3 = st.columns(3)
        for col, nom, cle in [(g1, "SARIMA", "grille_sarima"), (g2, "Random Forest", "grille_rf"),
                              (g3, "XGBoost", "grille_xgb")]:
            if R[cle] is not None:
                col.markdown(f"**{nom}**")
                col.dataframe(R[cle], use_container_width=True, hide_index=True, height=260)

# =================================================================== 5. QUALITÉ
with onglets[4]:
    html('<div class="section-titre">Contrôles automatiques sur les données nettoyées</div>'
         '<div class="section-sous">Recalculés à chaque ouverture du tableau de bord</div>')
    controles = [
        ("Jours attendus (calendrier)", qualite["jours_attendus"], "du premier au dernier jour", True),
        ("Jours manquants", qualite["jours_manquants"], "un jour absent reste vide, jamais remplacé par 0",
         qualite["jours_manquants"] == 0),
        ("Valeurs atypiques (IQR)", qualite["aberrants_iqr"], "signalées et conservées", True),
        ("Incohérences cargo", qualite["incoherences_cargo"], "cargo = conteneurs + vrac + divers + Ro-Ro",
         qualite["incoherences_cargo"] == 0),
        ("Incohérences total", qualite["incoherences_total"], "total = cargo + tankers",
         qualite["incoherences_total"] == 0),
        ("Jours à zéro escale", qualite["valeurs_nulles"], "aucun jour sans navire", True),
    ]
    colonnes = st.columns(3)
    for i, (lab, val, det, ok) in enumerate(controles):
        with colonnes[i % 3]:
            html(carte_kpi(lab, f"{val:,}".replace(",", " "), "", f"{'✅' if ok else '⚠️'} {det}",
                           couleur="" if ok else "brique"))
            st.write("")
    if R["stats"] is not None:
        html('<div class="section-titre">Statistiques descriptives</div>')
        st.dataframe(R["stats"].style.format(precision=2, decimal=",", thousands=" ")
                     .format("{:.0f}", subset=["n"]), use_container_width=True)
    with st.expander("Aperçu des 30 dernières lignes"):
        st.dataframe(df.tail(30).sort_index(ascending=False), use_container_width=True)

# =================================================================== 6. MÉTHODE
with onglets[5]:
    date_brut = D.date_fichier(CHEMINS["brut"])
    html('<div class="section-titre">Fiche de conception : indicateurs, décisions, fréquence, sources</div>'
         '<div class="section-sous">Chaque indicateur affiché répond à une décision précise</div>')
    fiche = pd.DataFrame([
        ["Prévision J+1", "SARIMA, prévision à 1 jour + intervalle", "Effectifs dockers, pilotes, remorqueurs du lendemain", "Quotidienne"],
        ["Moyenne prévue sur l'horizon", "Moyenne des prévisions sur 7 à 30 j", "Planning des postes à quai et des équipes", "Quotidienne"],
        ["Jours à risque d'affluence", "Borne haute ≥ centile choisi de l'historique", "Renforts, ouverture de créneaux supplémentaires", "Quotidienne"],
        ["Activité 7 j vs 28 j", "Variation relative des moyennes mobiles", "Détection précoce d'un ralentissement / d'une reprise", "Quotidienne"],
        ["Tendance annuelle", "28 derniers jours vs mêmes 28 jours (−52 semaines)", "Suivi stratégique du trafic", "Hebdomadaire"],
        ["Composition par type", "Somme mensuelle par catégorie de navire", "Affectation des terminaux spécialisés", "Mensuelle"],
        ["MAE / MASE du modèle", "Test final unique (435 jours)", "Degré de confiance dans les prévisions", "À chaque réentraînement"],
        ["Contrôles qualité", "Complétude, cohérence comptable, atypiques", "Valider la donnée avant décision", "À chaque mise à jour"],
    ], columns=["Indicateur", "Calcul", "Décision servie", "Fréquence"])
    st.dataframe(fiche, use_container_width=True, hide_index=True)

    m1, m2 = st.columns(2)
    with m1:
        html('<div class="section-titre">Sources</div>')
        html(f"""<div class="encart"><b>IMF PortWatch</b> — statistiques quotidiennes d'escales et de volumes
        par port, construites à partir de signaux AIS agrégés (portwatch.imf.org).<br>
        Entité : <code>port664</code> « Los Angeles-Long Beach ».<br>
        Période : {qualite['debut']:%d/%m/%Y} → {qualite['fin']:%d/%m/%Y}.<br>
        Fichier local daté du <b>{date_brut:%d/%m/%Y}</b> (date du fichier ; à remplacer par la date exacte
        de téléchargement si elle est connue).</div>""")
        html('<div class="section-titre">Chaîne de traitement</div>')
        html("""<div class="encart">① Données brutes (jamais modifiées) → ② nettoyage et contrôles →
        ③ analyses univariée, bivariée, temporelle → ④ variables : calendrier, retards J-1/7/14/28, moyennes mobiles
        (passé uniquement) → ⑤ découpage chronologique 70/15/15 → ⑥ réglage sur la validation →
        ⑦ test unique → ⑧ ré-estimation sur tout l'historique et prévision → ⑨ tableau de bord.</div>""")
    with m2:
        html('<div class="section-titre">Limites à connaître</div>')
        html("""<div class="encart alerte"><b>Périmètre</b> : PortWatch regroupe Los Angeles et Long Beach.
        Les chiffres ne concernent pas Los Angeles seul.</div>
        <div class="encart alerte"><b>Mesure indirecte</b> : les escales sont déduites de positions AIS ;
        un navire au signal coupé ou mal classé peut être manqué.</div>
        <div class="encart alerte"><b>Variables externes absentes</b> : météo, jours fériés, grèves, congestion
        ne sont pas dans le modèle (en attente de décision avec l'encadrant).</div>
        <div class="encart alerte"><b>Précision</b> : environ ±2,4 escales par jour en moyenne (≈ 24 % du trafic).
        Utile pour anticiper des tendances et des pics, pas pour un chiffre exact au navire près.</div>
        <div class="encart alerte"><b>Intervalle</b> : il suppose des erreurs gaussiennes alors que les escales
        sont des entiers positifs : c'est une approximation.</div>""")

html('<div style="text-align:center;color:#8a8d87;font-size:.8rem;margin-top:30px">'
     'Projet M2 Intelligence Artificielle et Modélisation des Données · Abdo Mohamed Houmed · '
     'Données IMF PortWatch</div>')

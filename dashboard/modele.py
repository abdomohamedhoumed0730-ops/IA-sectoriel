"""Modèle retenu (SARIMA) : prévisions et contrôle sur le jeu de test.

Le modèle et ses ordres ne sont PAS choisis ici : ils viennent de la grille de
validation enregistrée par src/run_modelisation.py (meilleure MAE de validation).
Le tableau de bord se contente de :
1. ré-estimer ce SARIMA sur TOUTE la série disponible, pour prévoir à partir de
   la vraie dernière date connue ;
2. reproduire l'évaluation du test (modèle estimé sur entraînement + validation,
   prévisions à un pas sur la période de test) pour afficher observé / prédit.
"""
import ast
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

ORDRE_DEFAUT = (1, 0, 1)
SAISON_DEFAUT = (1, 0, 1, 7)


def ordres_retenus(grille_sarima):
    """Lit les ordres du meilleur SARIMA (première ligne de la grille triée par MAE)."""
    if grille_sarima is None or grille_sarima.empty:
        return ORDRE_DEFAUT, SAISON_DEFAUT
    meilleur = grille_sarima.sort_values("MAE validation").iloc[0]
    return tuple(ast.literal_eval(meilleur["ordre"])), tuple(ast.literal_eval(meilleur["saisonnier"]))


def ajuster(serie, ordre, saison):
    """Estime un SARIMA. Les NaN éventuels sont gérés par le filtre de Kalman."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return SARIMAX(serie, order=ordre, seasonal_order=saison).fit(disp=False)


def prevoir(resultat, horizon=30, niveau=0.80):
    """Prévisions sur `horizon` jours avec intervalle de prévision au niveau demandé.

    L'intervalle suppose des erreurs gaussiennes : c'est une approximation
    (le nombre d'escales est un entier positif). On tronque donc la borne basse à 0.
    """
    fc = resultat.get_forecast(steps=horizon)
    ic = fc.conf_int(alpha=1 - niveau)
    return pd.DataFrame({
        "prevision": fc.predicted_mean.values,
        "bas": np.clip(ic.iloc[:, 0].values, 0, None),
        "haut": ic.iloc[:, 1].values,
    }, index=fc.predicted_mean.index).rename_axis("date")


def controle_test(serie, ordre, saison, part_train=0.70, part_val=0.15):
    """Reproduit le test final du projet.

    Même découpage chronologique 70/15/15 que src/modelisation.separer_chronologie.
    Le modèle est estimé sur entraînement + validation, puis appliqué (paramètres figés)
    à toute la série : chaque prédiction du test n'utilise que les jours précédents.
    """
    n = len(serie)
    n_tv = int(n * part_train) + int(n * part_val)
    res = ajuster(serie.iloc[:n_tv], ordre, saison)
    res_complet = res.apply(serie)
    test = serie.iloc[n_tv:]
    pred = res_complet.predict(start=test.index[0], end=test.index[-1])
    naif = serie.shift(1).loc[test.index]
    return pd.DataFrame({"observe": test, "prevu": pred, "naif": naif})

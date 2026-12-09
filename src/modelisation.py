"""Étapes 7 et 8 : séparation chronologique, modèles de référence et modèles principaux.

Les modèles principaux (SARIMA, Random Forest, XGBoost) sont des squelettes.
Vous les écrivez à l'étape 8, en suivant le plan du prompt. Ils ne renvoient rien de réel tant qu'ils ne sont pas complétés.
"""
import numpy as np


def separer_chronologie(df, part_train=0.70, part_val=0.15):
    """Découpe dans l'ordre temporel. Jamais de mélange aléatoire des dates."""
    n = len(df)
    i1 = int(n * part_train)
    i2 = int(n * (part_train + part_val))
    return df.iloc[:i1].copy(), df.iloc[i1:i2].copy(), df.iloc[i2:].copy()


def prevision_naive_un_pas(serie):
    """Référence naïve : la prévision de J est la valeur observée de J-1. Décalage, donc sans fuite."""
    return serie.shift(1)


def prevision_moyenne_mobile_un_pas(serie, fenetre=7):
    """Référence moyenne mobile : moyenne des `fenetre` jours précédents."""
    return serie.shift(1).rolling(fenetre, min_periods=fenetre).mean()


def prevision_naive_multi_horizon(serie_train, horizon):
    """Naïf sur un horizon de plusieurs jours : on répète la dernière valeur connue."""
    derniere = serie_train.dropna().iloc[-1]
    return np.full(horizon, derniere, dtype=float)


def modele_sarima(serie_train, ordre=(1, 1, 1), ordre_saisonnier=(0, 1, 1, 7)):
    """À compléter à l'étape 8 : SARIMA avec statsmodels (SARIMAX sans exogène)."""
    raise NotImplementedError("Étape 8 : à compléter avec statsmodels.")


def modele_random_forest(X_train, y_train):
    """À compléter à l'étape 8 : RandomForestRegressor de scikit-learn."""
    raise NotImplementedError("Étape 8 : à compléter avec scikit-learn.")


def modele_xgboost(X_train, y_train):
    """À compléter à l'étape 8 : XGBRegressor, uniquement si cela est justifié."""
    raise NotImplementedError("Étape 8 : à compléter avec xgboost.")

"""Métriques d'évaluation des prévisions.

- MAE, RMSE : plus la valeur est faible, meilleure est la prévision.
- MAPE : indéfinie si la réelle vaut 0 (fréquent pour des escales). Ce module renvoie NaN dans ce cas.
- WAPE : alternative robuste aux zéros. MASE : compare au modèle naïf saisonnier.
Les paires où une valeur manque sont ignorées.
"""
import numpy as np
import pandas as pd


def _alignes(y, yhat):
    y = np.asarray(y, dtype=float)
    yhat = np.asarray(yhat, dtype=float)
    ok = ~(np.isnan(y) | np.isnan(yhat))
    return y[ok], yhat[ok]


def mae(y, yhat):
    y, yhat = _alignes(y, yhat)
    return float(np.mean(np.abs(y - yhat))) if len(y) else np.nan


def rmse(y, yhat):
    y, yhat = _alignes(y, yhat)
    return float(np.sqrt(np.mean((y - yhat) ** 2))) if len(y) else np.nan


def mape(y, yhat):
    """Erreur absolue moyenne en %, sur les seules observations non nulles."""
    y, yhat = _alignes(y, yhat)
    masque = y != 0
    if not masque.any():
        return np.nan
    return float(100 * np.mean(np.abs((y[masque] - yhat[masque]) / y[masque])))


def wape(y, yhat):
    """Somme des erreurs absolues / somme des réelles, en %."""
    y, yhat = _alignes(y, yhat)
    total = np.sum(np.abs(y))
    if total == 0:
        return np.nan
    return float(100 * np.sum(np.abs(y - yhat)) / total)


def mase(y, yhat, y_train, saison=1):
    """MAE divisée par la MAE du naïf calculée sur l'entraînement (saison=1 : naïf de la veille par défaut).

    Inférieur à 1 = mieux que le naïf. Pour un naïf saisonnier, passer saison=7.
    """
    y_train = np.asarray(y_train, dtype=float)
    y_train = y_train[~np.isnan(y_train)]
    base = np.mean(np.abs(y_train[saison:] - y_train[:-saison]))
    if base == 0:
        return np.nan
    return float(mae(y, yhat) / base)


def tableau_comparatif(predictions, y_reel, y_train=None):
    """Tableau comparant plusieurs modèles sur la même période.

    predictions : dictionnaire {nom du modèle: série de prévisions alignée sur y_reel}.
    """
    lignes = []
    for nom, yhat in predictions.items():
        ligne = {
            "Modèle": nom,
            "MAE": mae(y_reel, yhat),
            "RMSE": rmse(y_reel, yhat),
            "MAPE (%)": mape(y_reel, yhat),
            "WAPE (%)": wape(y_reel, yhat),
        }
        if y_train is not None:
            ligne["MASE"] = mase(y_reel, yhat, y_train)
        lignes.append(ligne)
    return pd.DataFrame(lignes).set_index("Modèle")

"""Étape 5 : analyse temporelle de la série `portcalls`."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller


def moyennes_par_jour_semaine(df, col_date, cible):
    """Moyenne par jour de la semaine (0 = lundi)."""
    d = df[[col_date, cible]].copy()
    d["jour_semaine"] = d[col_date].dt.dayofweek
    return d.groupby("jour_semaine")[cible].mean()


def moyennes_mensuelles(df, col_date, cible):
    """Moyenne par mois calendaire."""
    d = df[[col_date, cible]].copy()
    d["mois"] = d[col_date].dt.month
    return d.groupby("mois")[cible].mean()


def test_adf(serie):
    """Test de Dickey-Fuller augmenté. p-valeur < 0,05 : on rejette la racine unitaire (série stationnaire)."""
    s = serie.dropna()
    stat, p_valeur, lags, n_obs, _, _ = adfuller(s, autolag="AIC")[:6]
    return {"statistique": stat, "p_valeur": p_valeur, "lags_retenus": lags, "observations": n_obs}


def decomposer(serie, periode=7):
    """Décomposition additive (tendance, saisonnalité hebdomadaire, résidu).

    Les trous sont comblés par interpolation UNIQUEMENT pour cette analyse exploratoire.
    Justifiez ce choix dans le rapport.
    """
    s = serie.interpolate(limit_direction="both")
    return seasonal_decompose(s, model="additive", period=periode)


def tracer_acf_pacf(serie, dossier, lags=60):
    """ACF et PACF sauvegardées en PNG."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    s = serie.dropna()
    fig, axes = plt.subplots(2, 1, figsize=(11, 7))
    plot_acf(s, lags=lags, ax=axes[0])
    plot_pacf(s, lags=lags, ax=axes[1], method="ywm")
    fig.tight_layout()
    chemin = dossier / "temporelle_acf_pacf.png"
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin

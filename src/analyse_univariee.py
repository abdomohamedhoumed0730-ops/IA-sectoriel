"""Étape 3 : analyse univariée de la cible `portcalls`."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def statistiques_descriptives(serie):
    """Statistiques demandées par le prompt.

    asymetrie : skewness ; aplatissement : kurtosis en excès (pandas renvoie 0 pour une loi normale).
    """
    s = pd.to_numeric(serie, errors="coerce").dropna()
    return pd.Series({
        "n": s.count(),
        "moyenne": s.mean(),
        "mediane": s.median(),
        "min": s.min(),
        "max": s.max(),
        "ecart_type": s.std(),
        "variance": s.var(),
        "q1": s.quantile(0.25),
        "q3": s.quantile(0.75),
        "asymetrie": s.skew(),
        "aplatissement": s.kurt(),
    })


def tracer_distribution(serie, dossier):
    """Histogramme et boxplot, sauvegardés en PNG."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    s = pd.to_numeric(serie, errors="coerce").dropna()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].hist(s, bins=40, color="#1f77b4", edgecolor="white")
    axes[0].set_title("Histogramme de portcalls")
    axes[1].boxplot(s, vert=True)
    axes[1].set_title("Boxplot de portcalls")
    fig.tight_layout()
    chemin = dossier / "univariee_distribution.png"
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin


def tracer_serie(df, col_date, cible, dossier):
    """Courbe chronologique de la cible, avec la moyenne mobile 7 jours (centrée à titre visuel)."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    d = df.set_index(col_date)[cible]
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(d.index, d.values, lw=0.6, color="#999999", label="Observations")
    ax.plot(d.index, d.rolling(7, min_periods=3).mean(), lw=1.5, color="#d62728", label="Moyenne mobile 7 j")
    ax.set_title("Escales quotidiennes (portcalls)")
    ax.legend()
    fig.tight_layout()
    chemin = dossier / "univariee_serie.png"
    fig.savefig(chemin, dpi=120)
    plt.close(fig)
    return chemin

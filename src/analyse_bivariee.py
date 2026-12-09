"""Étape 4 : relations entre `portcalls` et les autres variables.

Attention : portcalls_cargo, portcalls_tanker, import et export sont mesurés le MÊME jour que la cible.
Elles servent à comprendre le phénomène, pas à prévoir sans méthode appropriée (fuite de données).
Une corrélation ne démontre pas une causalité.
"""
import pandas as pd

VARIABLES_CANDIDATES = ["portcalls_cargo", "portcalls_tanker", "import", "export"]


def variables_disponibles(df, candidates=VARIABLES_CANDIDATES):
    """Ne retient que les colonnes réellement présentes dans le fichier."""
    return [v for v in candidates if v in df.columns]


def correlations(df, cible="portcalls", variables=None):
    """Corrélations de Pearson et de Spearman entre la cible et chaque variable."""
    variables = variables or variables_disponibles(df)
    sous = df[[cible] + variables].apply(pd.to_numeric, errors="coerce").dropna()
    pearson = sous.corr(method="pearson")[cible]
    spearman = sous.corr(method="spearman")[cible]
    return pd.DataFrame({"pearson": pearson, "spearman": spearman}).drop(index=cible, errors="ignore")

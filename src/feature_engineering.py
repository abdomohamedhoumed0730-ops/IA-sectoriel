"""Étape 6 : variables explicatives temporelles.

Règle absolue : aucune variable ne doit utiliser une valeur future.
- Les lags sont des décalages vers le passé (shift positif).
- Les moyennes et écarts-types mobiles partent de shift(1) : le jour courant n'est jamais inclus.

Remarque pour la prévision multi-jours : lag_1 n'est pas connu à J+7 ou J+30.
Il faut alors une stratégie adaptée (récursive ou directe). À expliquer dans le rapport.
"""
LAGS = (1, 7, 14, 28)
FENETRES = (7, 28)


def ajouter_calendrier(df, col_date="date"):
    df = df.copy()
    d = df[col_date]
    df["jour_semaine"] = d.dt.dayofweek
    df["jour_mois"] = d.dt.day
    df["mois"] = d.dt.month
    df["trimestre"] = d.dt.quarter
    df["annee"] = d.dt.year
    return df


def ajouter_lags(df, cible="portcalls", lags=LAGS):
    df = df.copy()
    for lag in lags:
        df[f"lag_{lag}"] = df[cible].shift(lag)
    return df


def ajouter_moyennes_mobiles(df, cible="portcalls", fenetres=FENETRES):
    df = df.copy()
    passe = df[cible].shift(1)  # on n'utilise que les jours précédents
    for w in fenetres:
        df[f"moy_mobile_{w}"] = passe.rolling(w, min_periods=w).mean()
        df[f"ecart_mobile_{w}"] = passe.rolling(w, min_periods=w).std()
    return df


def construire_features(df, cible="portcalls", col_date="date"):
    """Enchaîne calendrier, lags et moyennes mobiles.

    Les premières lignes contiennent des NaN (il n'existe pas d'historique avant le début).
    Elles sont retirées au moment de l'entraînement, pas ici.
    """
    df = ajouter_calendrier(df, col_date)
    df = ajouter_lags(df, cible)
    df = ajouter_moyennes_mobiles(df, cible)
    return df

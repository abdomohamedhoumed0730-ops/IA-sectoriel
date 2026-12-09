"""Étapes 1 et 2 : inspection et nettoyage des statistiques PortWatch.

Principes :
- les données brutes ne sont jamais modifiées : on lit data/raw et on écrit dans data/processed ;
- aucune valeur aberrante n'est supprimée automatiquement, elle est seulement signalée ;
- une date absente n'est pas transformée en zéro escale.
"""
from pathlib import Path

import pandas as pd

PORT_ID = "port664"  # « Los Angeles-Long Beach » : entité PortWatch regroupant les deux ports
PORT_NOM = "Los Angeles-Long Beach"
CIBLE = "portcalls"
COL_DATE = "date"


def charger_brut(chemin):
    """Charge le CSV brut sans le modifier.

    utf-8-sig retire le BOM présent au début du fichier.
    Le fichier complet fait environ 650 Mo : si la mémoire manque, ajoutez
    usecols=[...] pour ne lire que les colonnes utiles.
    """
    return pd.read_csv(Path(chemin), encoding="utf-8-sig", low_memory=False)


def filtrer_port(df, port_id=PORT_ID):
    """Garde uniquement le périmètre étudié (Los Angeles et Long Beach regroupés)."""
    return df.loc[df["portid"] == port_id].copy()


def convertir_dates(df, col=COL_DATE):
    """Convertit la colonne date. Accepte AAAA/MM/JJ (Daily_Ports_Data) et AAAA-MM-JJ (export API).

    Les dates qui ne correspondent à aucun des deux formats deviennent NaT.
    """
    df = df.copy()
    texte = df[col].astype(str).str.strip()
    parsees = pd.to_datetime(texte, format="%Y/%m/%d", errors="coerce")
    parsees = parsees.fillna(pd.to_datetime(texte, format="%Y-%m-%d", errors="coerce"))
    df[col] = parsees
    return df


def rapport_qualite(df, col=COL_DATE, cible=CIBLE):
    """Renvoie un dictionnaire de contrôles qualité. Ne modifie pas les données."""
    dates = df[col].dropna()
    observees = pd.DatetimeIndex(dates.unique())
    attendues = pd.date_range(dates.min(), dates.max(), freq="D")
    y = pd.to_numeric(df[cible], errors="coerce")
    return {
        "lignes": len(df),
        "colonnes": df.shape[1],
        "dates_invalides": int(df[col].isna().sum()),
        "doublons_de_date": int(dates.duplicated().sum()),
        "valeurs_manquantes_cible": int(y.isna().sum()),
        "valeurs_negatives_cible": int((y < 0).sum()),
        "valeurs_nulles_cible": int((y == 0).sum()),
        "date_min": dates.min(),
        "date_max": dates.max(),
        "jours_attendus": len(attendues),
        "jours_absents": len(attendues.difference(observees)),
    }


def signaler_aberrants_iqr(serie, facteur=1.5):
    """Marque les valeurs hors de [Q1 - 1,5 x IQR ; Q3 + 1,5 x IQR]. Ne supprime rien."""
    q1, q3 = serie.quantile([0.25, 0.75])
    iqr = q3 - q1
    return (serie < q1 - facteur * iqr) | (serie > q3 + facteur * iqr)


def nettoyer(df, col=COL_DATE, cible=CIBLE):
    """Trie, dédoublonne sur la date et réindexe sur un calendrier quotidien complet.

    Une date absente du fichier reste NaN dans la cible : elle n'est pas remplie par zéro.
    La colonne booléenne `date_absente` garde la trace de ces jours.
    """
    df = convertir_dates(df, col)
    df[cible] = pd.to_numeric(df[cible], errors="coerce")
    df = df.dropna(subset=[col]).sort_values(col)
    # Doublons de date : on garde la première ligne. Vérifiez d'abord qu'ils sont identiques.
    df = df.drop_duplicates(subset=col, keep="first").set_index(col)
    calendrier = pd.date_range(df.index.min(), df.index.max(), freq="D", name=col)
    df["_presente"] = True
    df = df.reindex(calendrier)
    df["date_absente"] = df["_presente"].isna()
    df = df.drop(columns="_presente")
    return df.reset_index()


def sauver_nettoye(df, chemin):
    """Écrit le fichier nettoyé dans data/processed (le brut reste intact)."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False, encoding="utf-8")
    return chemin

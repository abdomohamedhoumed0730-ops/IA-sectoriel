"""Chargement des données et calcul des indicateurs.

Aucune fonction de ce module ne dépend de Streamlit : on peut les tester
dans un notebook ou avec pytest. La mise en cache est faite dans app.py.
"""
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

CIBLE = "portcalls"
TYPES = ["portcalls_container", "portcalls_tanker", "portcalls_dry_bulk",
         "portcalls_roro", "portcalls_general_cargo"]
JOURS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MOIS_FR = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin",
           "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]


# ------------------------------------------------------------------ fichiers
def chemins(racine):
    racine = Path(racine)
    return {
        "brut": racine / "data" / "raw" / "portwatch_los_angeles_long_beach.csv",
        "nettoye": racine / "data" / "processed" / "portcalls_nettoye.csv",
        "tableaux": racine / "reports" / "tableaux",
    }


def date_fichier(chemin):
    """Date de dernière modification d'un fichier (sert de « date de récupération » affichée).

    Attention : c'est la date du fichier sur le disque, pas une date fournie par PortWatch.
    """
    chemin = Path(chemin)
    if not chemin.exists():
        return None
    return datetime.fromtimestamp(chemin.stat().st_mtime)


def charger_serie(chemin_nettoye):
    """Lit le fichier nettoyé et renvoie un DataFrame indexé par date, à fréquence journalière.

    asfreq("D") crée une ligne pour chaque jour du calendrier : un jour absent
    devient NaN (et non 0), conformément aux règles du projet.
    """
    df = pd.read_csv(chemin_nettoye, parse_dates=["date"])
    df = df.sort_values("date").set_index("date")
    colonnes = [CIBLE, "portcalls_cargo", *TYPES, "import", "export",
                "import_container", "export_container", "aberrant_iqr"]
    colonnes = [c for c in colonnes if c in df.columns]
    return df[colonnes].asfreq("D")


def charger_resultats(dossier_tableaux):
    """Charge les tableaux produits par src/run_modelisation.py (aucun recalcul)."""
    d = Path(dossier_tableaux)

    def lire(nom, **kw):
        f = d / nom
        return pd.read_csv(f, **kw) if f.exists() else None

    resume = None
    if (d / "resume_resultats.json").exists():
        resume = json.loads((d / "resume_resultats.json").read_text(encoding="utf-8"))
    return {
        "resume": resume,
        "comparaison": lire("comparaison_validation.csv"),
        "test": lire("metriques_test.csv"),
        "horizon": lire("erreur_par_horizon.csv"),
        "validation_croisee": lire("validation_croisee_temporelle.csv"),
        "grille_sarima": lire("grille_sarima_validation.csv"),
        "grille_rf": lire("grille_rf_validation.csv"),
        "grille_xgb": lire("grille_xgb_validation.csv"),
        "stats": lire("statistiques_univariees.csv", index_col=0),
        "correlations": lire("bivariee_correlations.csv", index_col=0),
        "previsions_rapport": lire("previsions_30_jours.csv"),
    }


# ------------------------------------------------------------------ indicateurs
def indicateurs_recents(serie):
    """Indicateurs de situation à la dernière date connue.

    Retourne un dictionnaire de nombres simples, faciles à afficher et à vérifier.
    La comparaison « an dernier » prend les mêmes 28 jours décalés de 364 jours
    (52 semaines exactement : on compare des lundis à des lundis).
    """
    s = serie.dropna()
    fin = s.index.max()
    moy7 = s.iloc[-7:].mean()
    moy28 = s.iloc[-28:].mean()
    an_dernier = s.loc[fin - pd.Timedelta(days=364 + 27): fin - pd.Timedelta(days=364)]
    moy28_an_dernier = an_dernier.mean() if len(an_dernier) else np.nan
    return {
        "derniere_date": fin,
        "dernier_jour": float(s.iloc[-1]),
        "moy7": float(moy7),
        "moy28": float(moy28),
        "var_7_vs_28": 100 * (moy7 - moy28) / moy28,
        "moy28_an_dernier": float(moy28_an_dernier),
        "var_an": 100 * (moy28 - moy28_an_dernier) / moy28_an_dernier,
        "moyenne_historique": float(s.mean()),
        "p10": float(s.quantile(0.10)),
        "p50": float(s.quantile(0.50)),
        "p90": float(s.quantile(0.90)),
    }


def niveau_charge(valeur, p10, p90):
    """Classe une valeur d'escales en trois niveaux opérationnels (seuils = quantiles historiques)."""
    if valeur >= p90:
        return "Forte affluence"
    if valeur <= p10:
        return "Activité faible"
    return "Normale"


def controles_qualite(df):
    """Contrôles de qualité reproductibles affichés dans l'onglet « Données ».

    Les deux contrôles de cohérence vérifient l'identité comptable de PortWatch :
    escales cargo = conteneurs + vrac + divers + Ro-Ro, et total = cargo + tankers.
    """
    s = df[CIBLE]
    attendus = pd.date_range(df.index.min(), df.index.max(), freq="D")
    somme_cargo = df[["portcalls_container", "portcalls_dry_bulk",
                      "portcalls_general_cargo", "portcalls_roro"]].sum(axis=1)
    ok = df[CIBLE].notna()
    return {
        "jours_attendus": len(attendus),
        "jours_observes": int(s.notna().sum()),
        "jours_manquants": int(s.isna().sum()),
        "valeurs_nulles": int((s == 0).sum()),
        "aberrants_iqr": int(df["aberrant_iqr"].fillna(False).astype(bool).sum())
        if "aberrant_iqr" in df else None,
        "incoherences_cargo": int((somme_cargo[ok] != df.loc[ok, "portcalls_cargo"]).sum()),
        "incoherences_total": int(((df["portcalls_cargo"] + df["portcalls_tanker"])[ok]
                                   != df.loc[ok, CIBLE]).sum()),
        "debut": df.index.min(),
        "fin": df.index.max(),
    }


def profil_hebdomadaire(serie):
    """Moyenne et intervalle interquartile des escales par jour de la semaine."""
    t = serie.dropna().to_frame("y")
    t["jour"] = t.index.dayofweek
    g = t.groupby("jour")["y"]
    res = pd.DataFrame({"moyenne": g.mean(), "q1": g.quantile(.25), "q3": g.quantile(.75)})
    res.index = [JOURS_FR[i] for i in res.index]
    return res


def matrice_mois_jour(serie):
    """Tableau croisé mois × jour de la semaine (moyenne des escales)."""
    t = serie.dropna().to_frame("y")
    t["mois"] = t.index.month
    t["jour"] = t.index.dayofweek
    m = t.pivot_table(index="mois", columns="jour", values="y", aggfunc="mean")
    m.index = [MOIS_FR[i - 1] for i in m.index]
    m.columns = [JOURS_FR[j][:3] + "." for j in m.columns]
    return m


def composition_mensuelle(df):
    """Escales mensuelles par type de navire (somme). Le dernier mois peut être incomplet."""
    return df[TYPES].resample("MS").sum(min_count=1)


def bilan_annuel(df):
    """Moyenne quotidienne et total par année, avec nombre de jours couverts."""
    g = df[CIBLE].groupby(df.index.year)
    return pd.DataFrame({"jours": g.count(), "total": g.sum(), "moyenne": g.mean()}).rename_axis("Année")


# ------------------------------------------------------------------ dates en français
# On n'utilise pas locale.setlocale : la locale française n'est pas toujours installée (Windows, serveurs).
JOURS_COURTS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS_LONGS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
              "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(d, style="courte"):
    """'courte' : sam. 05/12 · 'moyenne' : 4 décembre 2026 · 'longue' : vendredi 4 décembre 2026."""
    d = pd.Timestamp(d)
    if style == "courte":
        return f"{JOURS_COURTS[d.dayofweek]} {d:%d/%m}"
    if style == "moyenne":
        return f"{d.day} {MOIS_LONGS[d.month - 1]} {d.year}"
    return f"{JOURS_FR[d.dayofweek].lower()} {d.day} {MOIS_LONGS[d.month - 1]} {d.year}"

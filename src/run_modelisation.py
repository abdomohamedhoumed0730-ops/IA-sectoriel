"""Étapes 6 à 11 du prompt : features, séparation chronologique, modèles, comparaison, test final, prévisions.

Lancement depuis la racine du projet :  python src/run_modelisation.py

Règles appliquées :
- séparation chronologique 70 / 15 / 15 ;
- réglage des hyperparamètres uniquement sur la validation ;
- toutes les variables explicatives sont connues la veille (pas de fuite) ;
- le jeu de test est évalué UNE seule fois, avec le modèle retenu sur validation puis réentraîné sur train + validation ;
- les variables import / export / portcalls_cargo / portcalls_tanker sont exclues des prédicteurs.
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
warnings.filterwarnings("ignore")

from feature_engineering import construire_features
from modelisation import (
    separer_chronologie,
    prevision_naive_un_pas,
    prevision_moyenne_mobile_un_pas,
)
from evaluation import tableau_comparatif, mae, rmse, mape, wape, mase
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from statsmodels.tsa.statespace.sarimax import SARIMAX

RACINE = Path(__file__).resolve().parent.parent
REPORTS = RACINE / "reports"
REPORTS.mkdir(exist_ok=True)
CIBLE = "portcalls"

# Variables explicatives retenues : calendrier + passé de la cible uniquement.
# 'annee' est exclue : un arbre ne peut pas prédire une année absente de l'entraînement.
FEATURES = [
    "jour_semaine", "jour_mois", "mois", "trimestre",
    "lag_1", "lag_7", "lag_14", "lag_28",
    "moy_mobile_7", "moy_mobile_28", "ecart_mobile_7", "ecart_mobile_28",
]

# ---------------------------------------------------------------- données
p = pd.read_csv(RACINE / "data/processed/portcalls_nettoye.csv", parse_dates=["date"])
df = construire_features(p, cible=CIBLE)
train, val, test = separer_chronologie(df)

print("=== ETAPE 7 : separation chronologique ===")
for nom, part in [("Entrainement", train), ("Validation", val), ("Test", test)]:
    print(f"{nom:12s}: {part['date'].min().date()} -> {part['date'].max().date()}  ({len(part)} jours)")

serie_pleine = df.set_index("date")[CIBLE].asfreq("D")
y_train = train.set_index("date")[CIBLE].asfreq("D")
dates_val = val["date"]


def bloc_xy(bloc):
    """Lignes avec toutes les variables explicatives disponibles."""
    b = bloc.dropna(subset=FEATURES + [CIBLE])
    return b[FEATURES], b[CIBLE]


# ---------------------------------------------------------------- étape 8 : références
print("\n=== ETAPE 8 : modeles de reference (validation, un pas) ===")
pred_naive = prevision_naive_un_pas(df[CIBLE]).loc[val.index]
pred_mm7 = prevision_moyenne_mobile_un_pas(df[CIBLE], 7).loc[val.index]

# ---------------------------------------------------------------- étape 8 : SARIMA (réglage sur validation)
print("\n=== ETAPE 8 : SARIMA, reglage sur validation ===")
resultats_sarima = []
for p_ord in (0, 1, 2):
    for q_ord in (0, 1, 2):
        for P_ord in (0, 1):
            for Q_ord in (0, 1):
                ordre = (p_ord, 0, q_ord)
                saison = (P_ord, 0, Q_ord, 7)
                try:
                    res = SARIMAX(y_train, order=ordre, seasonal_order=saison).fit(disp=False)
                    res_app = res.apply(serie_pleine)
                    pred = res_app.predict(start=dates_val.iloc[0], end=dates_val.iloc[-1])
                    pred = pred.reindex(dates_val).values
                    resultats_sarima.append({
                        "ordre": ordre, "saison": saison,
                        "MAE_val": mae(val[CIBLE].values, pred),
                        "pred": pred, "aic": res.aic,
                    })
                except Exception as erreur:
                    print("echec", ordre, saison, erreur)

grille_sarima = pd.DataFrame(
    [{k: v for k, v in r.items() if k != "pred"} for r in resultats_sarima]
).sort_values("MAE_val")
print(grille_sarima.head(6).to_string(index=False))
meilleur_sarima = min(resultats_sarima, key=lambda r: r["MAE_val"])
pred_sarima = pd.Series(meilleur_sarima["pred"], index=val.index)
print("SARIMA retenu (validation) :", meilleur_sarima["ordre"], meilleur_sarima["saison"])

# ---------------------------------------------------------------- étape 8 : Random Forest
print("\n=== ETAPE 8 : Random Forest, reglage sur validation ===")
X_tr, y_tr = bloc_xy(train)
X_va, y_va = bloc_xy(val)
resultats_rf = []
for profondeur in (4, 8, None):
    for feuille in (5, 20):
        rf = RandomForestRegressor(
            n_estimators=300, max_depth=profondeur, min_samples_leaf=feuille,
            random_state=42, n_jobs=-1,
        ).fit(X_tr, y_tr)
        pred = rf.predict(df.loc[val.index, FEATURES].fillna(0).values)
        resultats_rf.append({"max_depth": profondeur, "min_samples_leaf": feuille,
                             "MAE_val": mae(val[CIBLE].values, pred), "pred": pred})
grille_rf = pd.DataFrame([{k: v for k, v in r.items() if k != "pred"} for r in resultats_rf])
print(grille_rf.sort_values("MAE_val").to_string(index=False))
meilleur_rf = min(resultats_rf, key=lambda r: r["MAE_val"])
pred_rf = pd.Series(meilleur_rf["pred"], index=val.index)

# ---------------------------------------------------------------- étape 8 : XGBoost
print("\n=== ETAPE 8 : XGBoost, reglage sur validation ===")
resultats_xgb = []
for profondeur in (3, 5):
    for taux in (0.03, 0.1):
        xgb = XGBRegressor(
            n_estimators=300, max_depth=profondeur, learning_rate=taux,
            subsample=0.8, colsample_bytree=0.8, random_state=42,
        ).fit(X_tr, y_tr)
        pred = xgb.predict(df.loc[val.index, FEATURES].fillna(0).values)
        resultats_xgb.append({"max_depth": profondeur, "learning_rate": taux,
                              "MAE_val": mae(val[CIBLE].values, pred), "pred": pred})
grille_xgb = pd.DataFrame([{k: v for k, v in r.items() if k != "pred"} for r in resultats_xgb])
print(grille_xgb.sort_values("MAE_val").to_string(index=False))
meilleur_xgb = min(resultats_xgb, key=lambda r: r["MAE_val"])
pred_xgb = pd.Series(meilleur_xgb["pred"], index=val.index)

# ---------------------------------------------------------------- étape 9 : comparaison
print("\n=== ETAPE 9 : comparaison sur validation ===")
predictions_val = {
    "Naif (J-1)": pred_naive,
    "Moyenne mobile 7 j": pred_mm7,
    "SARIMA": pred_sarima,
    "Random Forest": pred_rf,
    "XGBoost": pred_xgb,
}
comparaison_val = tableau_comparatif(predictions_val, val[CIBLE], y_train=train[CIBLE])
print(comparaison_val.round(3).to_string())
comparaison_val.round(4).to_csv(REPORTS / "comparaison_validation.csv")
grille_sarima.to_csv(REPORTS / "grille_sarima_validation.csv", index=False)
grille_rf.to_csv(REPORTS / "grille_rf_validation.csv", index=False)
grille_xgb.to_csv(REPORTS / "grille_xgb_validation.csv", index=False)

# meilleur modèle selon MAE de validation (seuls les 3 modèles principaux sont candidats)
candidats = {
    "SARIMA": comparaison_val.loc["SARIMA", "MAE"],
    "Random Forest": comparaison_val.loc["Random Forest", "MAE"],
    "XGBoost": comparaison_val.loc["XGBoost", "MAE"],
}
meilleur_nom = min(candidats, key=candidats.get)
print("\nMeilleur modele sur validation :", meilleur_nom, round(candidats[meilleur_nom], 3))

# ---------------------------------------------------------------- étape 10 : réentraînement + test unique
print("\n=== ETAPE 10 : test final (une seule evaluation) ===")
train_val = pd.concat([train, val])
serie_tv = train_val.set_index("date")[CIBLE].asfreq("D")
dates_test = test["date"]

if meilleur_nom == "SARIMA":
    m_final = SARIMAX(serie_tv, order=meilleur_sarima["ordre"], seasonal_order=meilleur_sarima["saison"]).fit(disp=False)
    pred_test = m_final.apply(serie_pleine).predict(start=dates_test.iloc[0], end=dates_test.iloc[-1]).reindex(dates_test).values
else:
    X_tv, y_tv = bloc_xy(train_val)
    if meilleur_nom == "Random Forest":
        m_final = RandomForestRegressor(
            n_estimators=300, max_depth=meilleur_rf["max_depth"],
            min_samples_leaf=meilleur_rf["min_samples_leaf"], random_state=42, n_jobs=-1,
        ).fit(X_tv, y_tv)
    else:
        m_final = XGBRegressor(
            n_estimators=300, max_depth=meilleur_xgb["max_depth"], learning_rate=meilleur_xgb["learning_rate"],
            subsample=0.8, colsample_bytree=0.8, random_state=42,
        ).fit(X_tv, y_tv)
    pred_test = m_final.predict(df.loc[test.index, FEATURES].fillna(0).values)

y_test = test[CIBLE].values
metriques_test = {
    "modele": meilleur_nom,
    "MAE": mae(y_test, pred_test),
    "RMSE": rmse(y_test, pred_test),
    "MAPE (%)": mape(y_test, pred_test),
    "WAPE (%)": wape(y_test, pred_test),
    "MASE": mase(y_test, pred_test, train_val[CIBLE]),
}
print(pd.Series(metriques_test).to_string())
pd.Series(metriques_test).to_csv(REPORTS / "metriques_test.csv")

plt.figure(figsize=(12, 4))
plt.plot(dates_test, y_test, lw=1, color="#555555", label="Observé")
plt.plot(dates_test, pred_test, lw=1, color="#d62728", label=f"Prédit ({meilleur_nom})")
plt.title("Test final : escales observées et prédites")
plt.legend()
plt.tight_layout()
plt.savefig(REPORTS / "test_final.png", dpi=120)
plt.close()

# ---------------------------------------------------------------- étape 11 : prévisions futures
print("\n=== ETAPE 11 : previsions futures ===")
derniere_date = df["date"].max()
print("Dernière date connue :", derniere_date.date())
HORIZON = 30


def caracteristiques_jour(historique, date):
    """Recrée exactement les variables de feature_engineering pour une date future."""
    h = np.asarray(historique, dtype=float)
    return {
        "jour_semaine": date.dayofweek, "jour_mois": date.day,
        "mois": date.month, "trimestre": date.quarter,
        "lag_1": h[-1], "lag_7": h[-7], "lag_14": h[-14], "lag_28": h[-28],
        "moy_mobile_7": h[-7:].mean(), "moy_mobile_28": h[-28:].mean(),
        "ecart_mobile_7": h[-7:].std(ddof=1), "ecart_mobile_28": h[-28:].std(ddof=1),
    }


if meilleur_nom == "SARIMA":
    m_final_fc = SARIMAX(serie_tv, order=meilleur_sarima["ordre"], seasonal_order=meilleur_sarima["saison"]).fit(disp=False)
    fc = m_final_fc.get_forecast(steps=HORIZON)
    valeurs = fc.predicted_mean.values
    intervalle = fc.conf_int(alpha=0.2).values  # intervalle à 80 %
    bas, haut = intervalle[:, 0], intervalle[:, 1]
    dates_fc = pd.date_range(derniere_date + pd.Timedelta(days=1), periods=HORIZON, freq="D")
else:
    historique = list(serie_tv.values)
    valeurs, bas, haut = [], None, None
    dates_fc = pd.date_range(derniere_date + pd.Timedelta(days=1), periods=HORIZON, freq="D")
    for d in dates_fc:
        x = pd.DataFrame([caracteristiques_jour(historique, d)])[FEATURES]
        y_hat = float(m_final.predict(x.values)[0])
        valeurs.append(y_hat)
        historique.append(y_hat)  # prévision récursive : la valeur prédite devient un passé
    valeurs = np.array(valeurs)
    print("Attention : prévision récursive, sans intervalle estimé correctement.")

tableau_fc = pd.DataFrame({"Date": dates_fc.date, "Prevision_escales": np.round(valeurs, 2)})
if bas is not None:
    tableau_fc["Borne_basse_80"] = np.round(bas, 2)
    tableau_fc["Borne_haute_80"] = np.round(haut, 2)
tableau_fc.to_csv(REPORTS / "previsions_30_jours.csv", index=False)
print("Prévision moyenne 7 j :", round(float(valeurs[:7].mean()), 2))
print("Prévision moyenne 14 j :", round(float(valeurs[:14].mean()), 2))
print("Prévision moyenne 30 j :", round(float(valeurs[:30].mean()), 2))
print(tableau_fc.head(7).to_string(index=False))

plt.figure(figsize=(12, 4))
plt.plot(serie_tv.index[-120:], serie_tv.values[-120:], color="#555555", lw=1, label="Observé (120 derniers jours)")
plt.plot(dates_fc, valeurs, color="#d62728", lw=1.5, label="Prévision")
if bas is not None:
    plt.fill_between(dates_fc, bas, haut, color="#d62728", alpha=0.15, label="Intervalle 80 %")
plt.title("Prévisions des escales sur 30 jours")
plt.legend()
plt.tight_layout()
plt.savefig(REPORTS / "previsions_30_jours.png", dpi=120)
plt.close()

print("\nFIN. Fichiers écrits dans", REPORTS)

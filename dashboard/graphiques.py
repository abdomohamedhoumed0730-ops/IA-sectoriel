"""Figures Plotly du tableau de bord.

Chaque fonction reçoit des données déjà calculées et renvoie une figure.
Règles de lecture appliquées partout :
- observé = trait anthracite / vert ; prévision = orange ; alerte = rouge brique ;
- les axes commencent à 0 quand on compare des quantités (barres) ;
- les infobulles donnent la valeur exacte et l'unité.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .theme import COULEURS, TYPES_NAVIRES

C = COULEURS


# Formats de dates numériques : sans cela, Plotly écrit les mois en anglais (« Sep », « Oct »).
# Les « tickformatstops » d'un gabarit ne s'appliquent pas : on les pose figure par figure.
FORMATS_DATES = [dict(dtickrange=[None, 86400000 * 20], value="%d/%m"),
                 dict(dtickrange=[86400000 * 20, "M11"], value="%m/%Y"),
                 dict(dtickrange=["M12", None], value="%Y")]


def _axe_dates(fig):
    fig.update_xaxes(tickformatstops=FORMATS_DATES, hoverformat="%d/%m/%Y")
    return fig


def _rgba(hexa, alpha):
    hexa = hexa.lstrip("#")
    r, g, b = (int(hexa[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ------------------------------------------------------------------ prévision
def figure_prevision(historique, prev, seuil_haut, seuil_bas, jours_historique=90, niveau=0.8):
    """Derniers jours observés + prévision avec intervalle + bandes de seuils opérationnels."""
    h = historique.dropna().iloc[-jours_historique:]
    fig = go.Figure()
    # zone « forte affluence » (au-dessus du 90e centile historique)
    x0, x1 = h.index.min(), prev.index.max()
    fig.add_hrect(y0=seuil_haut, y1=max(prev["haut"].max(), h.max()) + 2, fillcolor=_rgba(C["brique"], .08),
                  line_width=0, layer="below")
    fig.add_hline(y=seuil_haut, line=dict(color=C["brique"], dash="dot", width=1),
                  annotation_text=f"Seuil forte affluence ({seuil_haut:.0f})",
                  annotation_position="top left", annotation_font_color=C["brique"])
    fig.add_hline(y=seuil_bas, line=dict(color=C["gris"], dash="dot", width=1),
                  annotation_text=f"Seuil activité faible ({seuil_bas:.0f})",
                  annotation_position="bottom left", annotation_font_color=C["gris"])
    # historique
    fig.add_trace(go.Scatter(x=h.index, y=h.values, name="Escales observées", mode="lines",
                             line=dict(color=C["anthracite"], width=1.6),
                             hovertemplate="%{x|%d/%m/%Y}<br><b>%{y:.0f}</b> escales<extra></extra>"))
    fig.add_trace(go.Scatter(x=h.index, y=h.rolling(7).mean(), name="Moyenne mobile 7 j", mode="lines",
                             line=dict(color=C["foret"], width=2.4),
                             hovertemplate="Moyenne 7 j : %{y:.1f}<extra></extra>"))
    # intervalle de prévision
    fig.add_trace(go.Scatter(x=list(prev.index) + list(prev.index[::-1]),
                             y=list(prev["haut"]) + list(prev["bas"][::-1]),
                             fill="toself", fillcolor=_rgba(C["orange"], .18), line=dict(width=0),
                             name=f"Intervalle {int(niveau * 100)} %", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=prev.index, y=prev["prevision"], name="Prévision SARIMA",
                             mode="lines+markers", line=dict(color=C["orange"], width=2.6),
                             marker=dict(size=5),
                             customdata=np.c_[prev["bas"], prev["haut"]],
                             hovertemplate="%{x|%d/%m/%Y}<br><b>%{y:.1f}</b> escales prévues"
                                           "<br>intervalle : %{customdata[0]:.1f} – %{customdata[1]:.1f}<extra></extra>"))
    fig.add_vline(x=h.index.max(), line=dict(color=C["gris_clair"], width=1, dash="dash"))
    fig.add_annotation(x=h.index.max(), y=1.0, yref="paper", text="Aujourd'hui (dernière donnée)",
                       showarrow=False, xanchor="right", font=dict(size=11, color=C["gris"]))
    fig.update_layout(height=430, hovermode="x unified", yaxis_title="Escales par jour",
                      xaxis_range=[x0, x1 + pd.Timedelta(days=1)])
    return _axe_dates(fig)


def figure_calendrier_prevision(prev, seuil_haut, seuil_bas):
    """Barres journalières de la prévision, colorées selon le niveau de charge attendu."""
    couleurs = [C["brique"] if hh >= seuil_haut else C["orange"] if p >= seuil_haut - 2
                else C["gris_clair"] if p <= seuil_bas else C["foret"]
                for p, hh in zip(prev["prevision"], prev["haut"])]
    fig = go.Figure(go.Bar(
        x=prev.index, y=prev["prevision"], marker_color=couleurs,
        error_y=dict(type="data", symmetric=False, array=prev["haut"] - prev["prevision"],
                     arrayminus=prev["prevision"] - prev["bas"], color=C["gris"], thickness=1, width=0),
        hovertemplate="%{x|%d/%m}<br><b>%{y:.1f}</b> escales<extra></extra>"))
    fig.update_layout(height=300, yaxis_title="Escales prévues", bargap=0.25, showlegend=False,
                      xaxis=dict(tickmode="array", tickvals=list(prev.index),
                                 ticktext=[f"{['lun','mar','mer','jeu','ven','sam','dim'][d.dayofweek]}<br>{d:%d/%m}"
                                           if (len(prev) <= 14 or i % 2 == 0) else "" for i, d in enumerate(prev.index)]))
    return fig


# ------------------------------------------------------------------ historique
def figure_historique(serie, aberrants=None):
    """Série complète, moyenne mobile 28 j et points signalés (règle IQR) avec curseur de période."""
    s = serie.dropna()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.values, name="Escales / jour", mode="lines",
                             line=dict(color=_rgba(C["anthracite"], .35), width=1),
                             hovertemplate="%{x|%d/%m/%Y}<br><b>%{y:.0f}</b> escales<extra></extra>"))
    fig.add_trace(go.Scatter(x=s.index, y=s.rolling(28, min_periods=28).mean(), name="Moyenne mobile 28 j",
                             line=dict(color=C["foret"], width=2.6),
                             hovertemplate="Moyenne 28 j : %{y:.1f}<extra></extra>"))
    if aberrants is not None and aberrants.any():
        a = s[aberrants.reindex(s.index).fillna(False).astype(bool)]
        fig.add_trace(go.Scatter(x=a.index, y=a.values, mode="markers", name="Valeur atypique (IQR, conservée)",
                                 marker=dict(color=C["orange"], size=7, line=dict(color="white", width=1)),
                                 hovertemplate="%{x|%d/%m/%Y}<br>%{y:.0f} escales (atypique)<extra></extra>"))
    fig.update_layout(height=420, hovermode="x unified", yaxis_title="Escales par jour",
                      xaxis=dict(rangeslider=dict(visible=True, thickness=.06, bgcolor="#EFEAE0"),
                                 rangeselector=dict(buttons=[
                                     dict(count=3, label="3 mois", step="month", stepmode="backward"),
                                     dict(count=1, label="1 an", step="year", stepmode="backward"),
                                     dict(count=3, label="3 ans", step="year", stepmode="backward"),
                                     dict(step="all", label="Tout")],
                                     bgcolor="#EFEAE0", activecolor=C["orange_clair"],
                                     x=1, xanchor="right", y=1.08)))
    return _axe_dates(fig)


def figure_composition(compo, normaliser=False):
    """Aires empilées mensuelles par type de navire (valeurs ou parts en %)."""
    data = compo.div(compo.sum(axis=1), axis=0) * 100 if normaliser else compo
    fig = go.Figure()
    for col in compo.columns:
        nom, couleur = TYPES_NAVIRES[col]
        fig.add_trace(go.Scatter(x=data.index, y=data[col], name=nom, mode="lines", stackgroup="un",
                                 line=dict(width=.6, color=couleur), fillcolor=_rgba(couleur, .85),
                                 hovertemplate=f"{nom} : %{{y:.{1 if normaliser else 0}f}}{' %' if normaliser else ''}<extra></extra>"))
    fig.update_layout(height=380, hovermode="x unified",
                      yaxis_title="Part des escales (%)" if normaliser else "Escales par mois")
    return _axe_dates(fig)


def figure_profil_hebdo(profil):
    """Moyenne par jour de la semaine avec intervalle interquartile."""
    fig = go.Figure(go.Bar(
        x=profil.index, y=profil["moyenne"],
        marker_color=[C["orange"] if v == profil["moyenne"].max() else C["foret"] for v in profil["moyenne"]],
        error_y=dict(type="data", symmetric=False, array=profil["q3"] - profil["moyenne"],
                     arrayminus=profil["moyenne"] - profil["q1"], color=C["gris"], thickness=1.2, width=6),
        texttemplate="%{y:.1f}", textposition="inside", insidetextanchor="end",
        textfont=dict(color="white", size=12),
        hovertemplate="%{x}<br>moyenne : <b>%{y:.2f}</b><extra></extra>"))
    fig.update_layout(height=330, yaxis_title="Escales moyennes", yaxis_rangemode="tozero", showlegend=False)
    return fig


def figure_heatmap(matrice):
    """Carte de chaleur mois × jour de la semaine."""
    fig = go.Figure(go.Heatmap(
        z=matrice.values, x=matrice.columns, y=matrice.index,
        colorscale=[[0, "#F3EEE3"], [.5, C["foret_clair"]], [1, C["foret"]]],
        text=np.round(matrice.values, 1), texttemplate="%{text}", textfont=dict(size=11),
        hovertemplate="%{y} · %{x}<br>moyenne : <b>%{z:.2f}</b> escales<extra></extra>",
        colorbar=dict(title="Escales", thickness=10)))
    fig.update_layout(height=430, yaxis=dict(autorange="reversed"))
    return fig


def figure_annuelle(bilan):
    """Moyenne quotidienne par année (l'année en cours est signalée si incomplète)."""
    couleurs = [C["orange"] if j < 360 else C["foret"] for j in bilan["jours"]]
    fig = go.Figure(go.Bar(x=bilan.index.astype(str), y=bilan["moyenne"], marker_color=couleurs,
                           texttemplate="%{y:.2f}", textposition="outside",
                           customdata=np.c_[bilan["jours"], bilan["total"]],
                           hovertemplate="%{x}<br>moyenne : <b>%{y:.2f}</b>/jour<br>"
                                         "total : %{customdata[1]:,.0f} escales sur %{customdata[0]} jours<extra></extra>"))
    fig.update_layout(height=330, yaxis_title="Escales / jour (moyenne)", showlegend=False,
                      yaxis_range=[0, bilan["moyenne"].max() * 1.18])
    return fig


def figure_import_export(df):
    """Volumes mensuels importés / exportés (unité PortWatch : tonnes métriques)."""
    m = df[["import", "export"]].resample("MS").sum(min_count=1) / 1e6
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=m.index, y=m["import"], name="Importations", line=dict(color=C["foret"], width=2.4),
                             hovertemplate="Import : %{y:.2f} Mt<extra></extra>"))
    fig.add_trace(go.Scatter(x=m.index, y=m["export"], name="Exportations", line=dict(color=C["orange"], width=2.4),
                             hovertemplate="Export : %{y:.2f} Mt<extra></extra>"))
    fig.update_layout(height=330, hovermode="x unified", yaxis_title="Millions de tonnes / mois")
    return _axe_dates(fig)


def figure_correlations(corr):
    """Corrélations (Pearson, Spearman) de chaque variable avec la cible."""
    c = corr.sort_values("Pearson").rename(index=lambda n: n.replace("portcalls_", "escales ").replace("_", " "))
    fig = go.Figure()
    fig.add_trace(go.Bar(y=c.index, x=c["Pearson"], orientation="h", name="Pearson", marker_color=C["foret"]))
    fig.add_trace(go.Bar(y=c.index, x=c["Spearman"], orientation="h", name="Spearman", marker_color=C["orange_clair"]))
    fig.update_layout(height=max(300, 26 * len(c)), barmode="group", xaxis_title="Corrélation avec portcalls",
                      xaxis_range=[min(0, c.values.min()) - .05, 1])
    return fig


# ------------------------------------------------------------------ modèles
def figure_comparaison(comp, metrique="MAE", retenu="SARIMA"):
    """Barres horizontales triées : plus court = meilleur."""
    c = comp.sort_values(metrique, ascending=False)
    couleurs = [C["orange"] if m == retenu else (C["gris_clair"] if m.startswith(("Naïf", "Moyenne")) else C["foret"])
                for m in c["Modèle"]]
    fig = go.Figure(go.Bar(y=c["Modèle"], x=c[metrique], orientation="h", marker_color=couleurs,
                           texttemplate="%{x:.3f}", textposition="outside",
                           hovertemplate="%{y}<br>" + metrique + " : <b>%{x:.3f}</b><extra></extra>"))
    fig.update_layout(height=320, xaxis_title=f"{metrique} sur la validation (plus petit = meilleur)",
                      xaxis_range=[0, c[metrique].max() * 1.18], showlegend=False)
    return fig


def figure_test(ctrl, jours=None):
    """Test final : observé contre prévision à un pas du SARIMA."""
    t = ctrl if jours is None else ctrl.iloc[-jours:]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t.index, y=t["observe"], name="Observé", mode="lines",
                             line=dict(color=C["anthracite"], width=1.3),
                             hovertemplate="Observé : <b>%{y:.0f}</b><extra></extra>"))
    fig.add_trace(go.Scatter(x=t.index, y=t["prevu"], name="Prévu (SARIMA, J-1)", mode="lines",
                             line=dict(color=C["orange"], width=2.2),
                             hovertemplate="Prévu : <b>%{y:.1f}</b><extra></extra>"))
    fig.update_layout(height=360, hovermode="x unified", yaxis_title="Escales par jour")
    return _axe_dates(fig)


def figure_residus(ctrl):
    """Distribution des erreurs (observé − prévu) sur le test."""
    r = (ctrl["observe"] - ctrl["prevu"]).dropna()
    fig = go.Figure(go.Histogram(x=r, nbinsx=31, marker_color=C["foret"], opacity=.9,
                                 hovertemplate="erreur %{x}<br>%{y} jours<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=C["anthracite"], width=1))
    fig.add_vline(x=r.mean(), line=dict(color=C["orange"], dash="dash"),
                  annotation_text=f"biais moyen {r.mean():+.2f}".replace(".", ","), annotation_position="top right")
    fig.update_layout(height=320, xaxis_title="Erreur (observé − prévu), en escales", yaxis_title="Nombre de jours",
                      showlegend=False, bargap=.05)
    return fig


def figure_horizon(hz):
    """MAE en fonction de l'horizon de prévision, pour SARIMA et les références plates."""
    x = hz.iloc[:, 0].astype(str) + " j"
    styles = {"SARIMA": (C["orange"], 3), "Moyenne mobile 7 j (plate)": (C["foret"], 2), "Naïf (plat)": (C["gris"], 2)}
    noms_courts = {"Moyenne mobile 7 j (plate)": "Moy. mobile 7 j", "Naïf (plat)": "Naïf"}
    fig = go.Figure()
    for col in hz.columns[1:]:
        couleur, ep = styles.get(col, (C["anthracite"], 2))
        fig.add_trace(go.Scatter(x=x, y=hz[col], name=noms_courts.get(col, col), mode="lines+markers", line=dict(color=couleur, width=ep),
                                 marker=dict(size=9), hovertemplate=col + " : <b>%{y:.2f}</b><extra></extra>"))
    fig.update_layout(height=320, yaxis_title="MAE (escales)", xaxis_title="Horizon de prévision",
                      yaxis_rangemode="tozero", hovermode="x unified")
    return fig


def figure_validation_croisee(vc):
    """MAE par bloc de validation croisée temporelle (fenêtre croissante)."""
    fig = go.Figure()
    for col, couleur in [("MAE linéaire", C["foret"]), ("MAE Random Forest", C["orange"])]:
        if col in vc:
            fig.add_trace(go.Scatter(x=vc["bloc"].astype(str), y=vc[col], name=col.replace("MAE ", "").capitalize(),
                                     mode="lines+markers", line=dict(color=couleur, width=2.4), marker=dict(size=9),
                                     hovertemplate="bloc %{x}<br>MAE : <b>%{y:.3f}</b><extra></extra>"))
    fig.update_layout(height=320, xaxis_title="Bloc de validation",
                      yaxis_title="MAE", hovermode="x unified")
    return fig

"""Apparence du tableau de bord : palette, CSS et gabarit Plotly.

Tout ce qui est visuel est ici. Les autres modules importent les constantes
(COULEURS, TYPES_NAVIRES) plutôt que d'écrire des codes couleur en dur.
"""
import plotly.graph_objects as go
import plotly.io as pio

# ------------------------------------------------------------------ palette
# Vert forêt = information principale ; orange conteneur = prévision / alerte douce ;
# rouge brique = alerte forte ; sable = fond ; anthracite = texte.
COULEURS = {
    "foret": "#1E5945",
    "foret_clair": "#5E8C76",
    "orange": "#D9731A",
    "orange_clair": "#F2B47E",
    "brique": "#A63D2F",
    "or": "#B8912F",
    "anthracite": "#1F2421",
    "gris": "#6B6F6A",
    "gris_clair": "#C9C4B8",
    "sable": "#F6F3EC",
    "carte": "#FFFFFF",
}

# Une couleur fixe par type de navire, réutilisée dans tous les graphiques.
TYPES_NAVIRES = {
    "portcalls_container": ("Porte-conteneurs", "#D9731A"),
    "portcalls_tanker": ("Pétroliers / tankers", "#1F2421"),
    "portcalls_dry_bulk": ("Vraquiers", "#1E5945"),
    "portcalls_roro": ("Rouliers (Ro-Ro)", "#B8912F"),
    "portcalls_general_cargo": ("Marchandises diverses", "#8FA89B"),
}

POLICE = "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"


def enregistrer_gabarit_plotly():
    """Crée un gabarit Plotly « port » et le rend actif par défaut."""
    gabarit = go.layout.Template()
    gabarit.layout = go.Layout(
        font=dict(family=POLICE, size=13, color=COULEURS["anthracite"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=[COULEURS["foret"], COULEURS["orange"], COULEURS["anthracite"],
                  COULEURS["or"], COULEURS["brique"], COULEURS["foret_clair"]],
        margin=dict(l=16, r=20, t=44, b=16),
        hoverlabel=dict(bgcolor="white", font_size=13, font_family=POLICE),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)"),
        # Formats de dates numériques : Plotly afficherait sinon les mois en anglais.
        xaxis=dict(showgrid=False, linecolor=COULEURS["gris_clair"], ticks="outside",
                   tickcolor=COULEURS["gris_clair"]),
        yaxis=dict(gridcolor="#E7E1D4", zeroline=False),
        title=dict(font=dict(size=15), x=0, xanchor="left"),
        separators=", ",  # virgule décimale et espace des milliers (format français)
    )
    pio.templates["port"] = gabarit
    pio.templates.default = "simple_white+port"


# ------------------------------------------------------------------ CSS
# Le CSS ne change que l'apparence des blocs Streamlit (cartes, onglets, barre latérale).
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText {{ font-family: {POLICE}; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1400px; }}
#MainMenu, footer {{ visibility: hidden; }}

/* ---------- bandeau d'en-tête ---------- */
.hero {{
  background: linear-gradient(120deg, {COULEURS['anthracite']} 0%, #2B3A33 55%, {COULEURS['foret']} 100%);
  border-radius: 18px; padding: 26px 32px; color: #F6F3EC; margin-bottom: 18px;
  position: relative; overflow: hidden;
}}
.hero:after {{  /* bandes « conteneurs » décoratives, discrètes */
  content: ""; position: absolute; right: -40px; top: 0; bottom: 0; width: 320px;
  background: repeating-linear-gradient(90deg, rgba(217,115,26,.22) 0 26px, rgba(0,0,0,0) 26px 34px);
  transform: skewX(-18deg);
}}
.hero h1 {{ font-size: 1.9rem; font-weight: 800; margin: 0 0 4px 0; color: #FFFFFF; letter-spacing: -.02em; }}
.hero p {{ margin: 0; opacity: .85; font-size: .98rem; }}
.hero .badges {{ margin-top: 14px; display: flex; gap: 8px; flex-wrap: wrap; position: relative; z-index: 1; }}
.badge {{ background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18);
  padding: 4px 11px; border-radius: 999px; font-size: .8rem; }}
.badge.accent {{ background: {COULEURS['orange']}; border-color: {COULEURS['orange']}; color: #fff; font-weight: 600; }}

/* ---------- cartes indicateurs ---------- */
.kpi {{
  background: {COULEURS['carte']}; border-radius: 14px; padding: 16px 18px 14px 18px;
  border: 1px solid #E6E0D3; box-shadow: 0 1px 2px rgba(31,36,33,.04), 0 6px 18px rgba(31,36,33,.05);
  min-height: 182px; border-top: 4px solid {COULEURS['foret']};
}}
.kpi.orange {{ border-top-color: {COULEURS['orange']}; }}
.kpi.brique {{ border-top-color: {COULEURS['brique']}; }}
.kpi.or {{ border-top-color: {COULEURS['or']}; }}
.kpi .label {{ font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; color: {COULEURS['gris']}; font-weight: 600; }}
.kpi .valeur {{ font-size: 2.05rem; font-weight: 800; color: {COULEURS['anthracite']}; line-height: 1.15; margin-top: 4px; }}
.kpi .unite {{ font-size: .95rem; font-weight: 500; color: {COULEURS['gris']}; margin-left: 4px; }}
.kpi .detail {{ font-size: .83rem; color: {COULEURS['gris']}; margin-top: 4px; }}
.kpi .delta-up {{ color: {COULEURS['foret']}; font-weight: 600; }}
.kpi .delta-down {{ color: {COULEURS['brique']}; font-weight: 600; }}
.kpi .decision {{ font-size: .76rem; margin-top: 8px; padding-top: 8px; border-top: 1px dashed #E2DCCD; color: {COULEURS['foret']}; }}

/* ---------- encadrés ---------- */
.encart {{ background: #FFFFFF; border: 1px solid #E6E0D3; border-left: 5px solid {COULEURS['foret']};
  border-radius: 12px; padding: 14px 18px; margin: 6px 0 12px 0; font-size: .93rem; }}
.encart.alerte {{ border-left-color: {COULEURS['brique']}; }}
.encart.info {{ border-left-color: {COULEURS['orange']}; }}
.encart b {{ color: {COULEURS['anthracite']}; }}
.section-titre {{ font-size: 1.15rem; font-weight: 700; margin: 14px 0 2px 0; color: {COULEURS['anthracite']}; }}
.section-sous {{ font-size: .88rem; color: {COULEURS['gris']}; margin-bottom: 8px; }}

/* ---------- onglets ---------- */
.stTabs [role="tablist"] {{ gap: 4px; background: #ECE6D9; padding: 5px; border-radius: 12px; }}
.stTabs [role="tab"] {{ height: 42px; border-radius: 9px; padding: 0 16px !important; }}
.stTabs [role="tab"] p {{ font-weight: 600; font-size: .93rem; }}
.stTabs [role="tab"][aria-selected="true"] {{ background: #FFFFFF; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* ---------- barre latérale ---------- */
section[data-testid="stSidebar"] {{ background: {COULEURS['anthracite']}; }}
section[data-testid="stSidebar"] * {{ color: #EDE8DD; }}
section[data-testid="stSidebar"] .stSlider [data-baseweb="slider"] div[role="slider"] {{ background: {COULEURS['orange']}; }}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,.15); }}
.side-titre {{ font-weight: 800; font-size: 1.15rem; color: #fff !important; }}
.side-petit {{ font-size: .8rem; opacity: .75; }}

/* ---------- cadre des graphiques ---------- */
div[data-testid="stPlotlyChart"] {{ background: #FFFFFF; border: 1px solid #E6E0D3; border-radius: 14px; overflow: hidden; }}
[data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none; }}
div[data-testid="stDataFrame"] {{ border-radius: 12px; overflow: hidden; }}
</style>
"""


def carte_kpi(label, valeur, unite="", detail="", decision="", couleur=""):
    """Renvoie le HTML d'une carte indicateur.

    label    : nom de l'indicateur ;
    valeur   : chiffre principal (déjà formaté) ;
    detail   : contexte (comparaison, intervalle) ;
    decision : à quoi sert l'indicateur, affiché en bas de la carte.
    """
    bloc_decision = f'<div class="decision">➜ {decision}</div>' if decision else ""
    return f"""
    <div class="kpi {couleur}">
      <div class="label">{label}</div>
      <div class="valeur">{valeur}<span class="unite">{unite}</span></div>
      <div class="detail">{detail}</div>
      {bloc_decision}
    </div>"""


def delta_html(valeur, suffixe="%", inverse=False):
    """Flèche colorée pour une variation (vert si hausse, sauf si inverse=True)."""
    if valeur is None or valeur != valeur:  # NaN
        return "—"
    bon = (valeur >= 0) != inverse
    classe = "delta-up" if bon else "delta-down"
    fleche = "▲" if valeur >= 0 else "▼"
    return f'<span class="{classe}">{fleche} {abs(valeur):.1f}{suffixe}</span>'

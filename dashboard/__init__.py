"""Modules du tableau de bord Streamlit.

- theme.py      : couleurs, CSS et gabarit Plotly (l'apparence) ;
- donnees.py    : chargement des données et calcul des indicateurs (le « quoi ») ;
- modele.py     : SARIMA retenu, prévisions et contrôle a posteriori (le « combien demain ») ;
- graphiques.py : figures Plotly (la mise en forme des résultats).

Séparer ces rôles permet de tester les calculs sans lancer l'interface,
et de changer le design sans toucher aux calculs.
"""

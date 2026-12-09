# Prévision du nombre d'arrivées de navires au port de Los Angeles

Projet M2 Intelligence Artificielle et Modélisation des Données.
Sujet : prévoir `portcalls` (nombre d'escales par jour) à partir des statistiques historiques de l'IMF PortWatch.

## Périmètre (à respecter)

- Source unique : statistiques agrégées IMF PortWatch.
- Pas de trajectoires AIS individuelles, pas de MMSI, pas de coordonnées GPS, pas de données NOAA.
- Limite à signaler dans le rapport : PortWatch regroupe Los Angeles et Long Beach dans une même entité (`portid = port664`, « Los Angeles-Long Beach »). Les observations ne représentent donc pas Los Angeles seul.
- Les escales PortWatch sont elles-mêmes construites à partir de données AIS agrégées. Vérifiez la méthodologie PortWatch et citez-la dans le rapport.

## Points à trancher avec l'encadrant avant de modéliser

- Le sujet de l'étude de cas (PDF, groupe 3) demande d'ajouter la météo et les jours fériés. Le prompt du projet interdit les sources hors PortWatch. Il faut une décision écrite avant d'intégrer ces variables.
- Les variables `import`, `export` et `portcalls_cargo` / `portcalls_tanker` sont mesurées le même jour que la cible. Elles ne sont pas connues au moment de la prévision : on peut les étudier, mais pas les utiliser comme prédicteurs sans méthode adaptée.

## Structure

```
PREVISION_PORT_LOS_ANGELES/
├── data/
│   ├── raw/          Daily_Ports_Data.csv (copie, jamais modifiée)
│   └── processed/    fichiers produits par le nettoyage
├── notebooks/        PROJET_COMPLET_prevision_escales.ipynb (notebook unique) ; archive_anciens/ (anciens notebooks)
├── src/              fonctions réutilisables
├── models/           modèles sauvegardés
├── reports/          figures et tableaux exportés
├── app.py            tableau de bord Streamlit (point d'entrée)
├── dashboard/        modules du tableau de bord (données, modèle, graphiques, thème)
├── docs/             fiche de conception + maquettes (captures d'écran)
├── .streamlit/       thème de l'application
├── requirements.txt
└── README.md
```

## Mise en route dans VS Code (Windows)

1. Ouvrez le dossier du projet : `File > Open Folder`, puis choisissez `PREVISION_PORT_LOS_ANGELES`.
2. Ouvrez un terminal (`Terminal > New Terminal`) et créez l'environnement virtuel :

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

`requirements-dev.txt` installe tout (notebooks, modélisation, tableau de bord). `requirements.txt` ne contient que le nécessaire au tableau de bord : c'est lui que lit le serveur de déploiement.

3. Dans VS Code, installez les extensions « Python » et « Jupyter ».
4. Ouvrez le notebook `PROJET_COMPLET_prevision_escales.ipynb`, puis choisissez le noyau `.venv` (bouton « Select Kernel » en haut à droite).
5. Pour lancer l'interface plus tard : `streamlit run app.py`.

## Données

Le fichier `Daily_Ports_Data.csv` fait environ 650 Mo : il n'est pas inclus dans ce zip. Copiez-le dans `data/raw/` depuis votre `tp.zip` (dossier `tp/`). Ne modifiez jamais ce fichier : les scripts le lisent seulement.

Le chargement complet demande beaucoup de mémoire vive. Si votre machine rame, filtrez à la lecture (voir le commentaire dans `src/nettoyage.py`).

## Ordre de travail

Le notebook unique suit les étapes dans l'ordre : nettoyage, valeurs manquantes, analyses univariée, bivariée et temporelle, puis modélisation et prévisions. Exécutez les cellules dans l'ordre (« Exécuter tout »).

## Règles méthodologiques

- Aucune valeur n'est supprimée automatiquement. Chaque décision de nettoyage est justifiée dans la section 2 du notebook.
- Une date absente n'est pas un zéro : elle reste manquante.
- Séparation chronologique uniquement : entraînement 70 %, validation 15 %, test 15 %.
- Le jeu de test n'est consulté qu'une seule fois, à la fin.
- Les résultats affichés dans les notebooks sont ceux que vous obtenez en exécutant le code. Aucun chiffre de ce squelette n'est une mesure.

## Tableau de bord

Lancement, depuis la racine du projet, environnement activé :

```
streamlit run app.py
```

Le navigateur s'ouvre sur `http://localhost:8501`. Six onglets : Synthèse, Prévisions, Activité & saisonnalité, Performance du modèle, Qualité des données, Méthode & sources.

- **Données lues** : `data/processed/portcalls_nettoye.csv` et les tableaux de `reports/tableaux/` (produits par `src/run_modelisation.py`).
- **Modèle** : le SARIMA retenu sur la validation est ré-estimé sur toute la série au démarrage (quelques secondes, puis mis en cache) pour prévoir à partir de la dernière date connue.
- **Contrôle** : l'onglet Performance recalcule la MAE du test et vérifie qu'elle est identique à celle du rapport.
- **Conception** : indicateurs, décisions servies, fréquences, sources et limites dans `docs/FICHE_CONCEPTION.md` ; maquettes dans `docs/maquettes/`.

| Fichier | Rôle |
|---|---|
| `app.py` | Mise en page uniquement (onglets, colonnes, textes) |
| `dashboard/donnees.py` | Chargement, indicateurs, contrôles qualité (sans Streamlit : testable seul) |
| `dashboard/modele.py` | SARIMA : prévisions et reproduction du test final |
| `dashboard/graphiques.py` | Figures Plotly |
| `dashboard/theme.py` | Palette, CSS, gabarit Plotly |

## Déploiement en ligne (Streamlit Community Cloud)

Le tableau de bord est publié gratuitement depuis le dépôt GitHub.

1. Pousser le projet sur GitHub (dépôt public ou privé).
2. Aller sur https://share.streamlit.io et se connecter avec son compte GitHub.
3. « Create app » → choisir le dépôt, la branche `main` et le fichier `app.py`.
4. Dans « Advanced settings », choisir Python 3.12.
5. « Deploy » : l'application est accessible par un lien du type `https://<nom>.streamlit.app`.

Mise à jour : chaque `git push` sur `main` redéploie automatiquement l'application.
Pour actualiser les données, remplacer `data/processed/portcalls_nettoye.csv` et les tableaux de `reports/tableaux/`, puis pousser.

Aucune clé ni mot de passe n'est nécessaire. Si un jour une clé d'API est ajoutée, elle va dans les « Secrets » de Streamlit Cloud, jamais dans le code (`.streamlit/secrets.toml` est exclu par `.gitignore`).

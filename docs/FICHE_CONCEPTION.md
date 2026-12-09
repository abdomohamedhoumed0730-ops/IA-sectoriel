# Fiche de conception du tableau de bord

**Projet** : prévision du nombre d'escales quotidiennes au port de Los Angeles – Long Beach
**Application** : `app.py` (Streamlit) · **Maquettes** : dossier `docs/maquettes/`

---

## 1. Question à laquelle répond le tableau de bord

> Combien de navires arriveront dans les prochains jours, avec quelle incertitude, et quand faut-il renforcer les équipes ?

**Utilisateurs visés** : responsable d'exploitation portuaire, planificateur des postes à quai, services de pilotage et de remorquage.

## 2. Indicateurs, décisions servies et fréquence

| # | Indicateur | Calcul | Décision servie | Fréquence de mise à jour |
|---|---|---|---|---|
| 1 | Prévision J+1 | SARIMA(1,0,1)×(1,0,1,7), prévision à 1 jour + intervalle 80 % ou 95 % | Effectifs (dockers, pilotes, remorqueurs) du lendemain | Quotidienne |
| 2 | Moyenne prévue sur l'horizon | Moyenne des prévisions sur 7 à 30 jours (horizon réglable) | Planning des postes à quai et des équipes | Quotidienne |
| 3 | Jours à risque d'affluence | Nombre de jours dont la **borne haute** dépasse un centile de l'historique (90ᵉ par défaut, soit 14 escales) | Renforts, créneaux supplémentaires | Quotidienne |
| 4 | Activité 7 j vs 28 j | (moyenne 7 j − moyenne 28 j) / moyenne 28 j | Détection précoce d'un ralentissement ou d'une reprise | Quotidienne |
| 5 | Tendance annuelle | 28 derniers jours vs mêmes 28 jours décalés de 364 jours (52 semaines : on compare les mêmes jours de la semaine) | Suivi stratégique du trafic | Hebdomadaire |
| 6 | Composition par type de navire | Somme mensuelle des escales par catégorie PortWatch | Affectation des terminaux spécialisés | Mensuelle |
| 7 | Erreur du modèle (MAE, MASE) | Test final unique sur 435 jours (26/09/2025 → 04/12/2026) | Niveau de confiance accordé aux prévisions | À chaque réentraînement |
| 8 | Contrôles qualité | Complétude du calendrier, cohérence comptable (cargo = conteneurs + vrac + divers + Ro-Ro ; total = cargo + tankers), valeurs atypiques IQR | Valider la donnée avant toute décision | À chaque mise à jour des données |

## 3. Sources

| Source | Contenu utilisé | Accès | Date de récupération |
|---|---|---|---|
| IMF PortWatch (portwatch.imf.org) | Escales et volumes quotidiens, entité `port664` « Los Angeles-Long Beach », 01/01/2019 → 04/12/2026 | Fichier CSV `data/raw/portwatch_los_angeles_long_beach.csv` | Fichier daté du 09/12/2026 — **à confirmer** avec la date exacte du téléchargement |

Aucune autre source n'est utilisée (pas de clé d'API, donc aucune clé dans le code). La météo et les jours fériés ne sont pas intégrés : la décision doit être prise avec l'encadrant (voir le README).

## 4. Organisation des écrans

| Onglet | Contenu | Rôle |
|---|---|---|
| 🧭 Synthèse | 8 cartes indicateurs, graphique « historique + prévision », lecture rapide générée automatiquement | Décider en 30 secondes |
| 📈 Prévisions | Prévision jour par jour colorée selon le niveau attendu, tableau détaillé, export CSV | Planifier |
| 🚢 Activité & saisonnalité | Historique complet (zoom), cycle hebdomadaire, moyennes annuelles, composition, carte de chaleur mois × jour, corrélations, import / export | Comprendre le trafic |
| 🧪 Performance du modèle | Comparaison des 6 modèles, test final reproduit, distribution des erreurs, erreur par horizon, validation croisée, grilles d'hyperparamètres | Justifier le choix du modèle |
| 🗂️ Qualité des données | Contrôles automatiques, statistiques descriptives, dernières lignes | Faire confiance à la donnée |
| 📘 Méthode & sources | Cette fiche, sources, chaîne de traitement, limites | Transparence |

**Réglages (barre latérale)** : horizon (7 à 30 j), niveau de l'intervalle (80 / 95 %), seuil d'affluence (80ᵉ à 95ᵉ centile), longueur de l'historique affiché.

## 5. Choix de conception

- **Une couleur = un sens** : vert forêt = observé / normal, orange = prévision, rouge brique = alerte, gris = référence simple. Les mêmes couleurs dans tous les graphiques.
- **Chaque carte indique la décision qu'elle sert** (ligne « ➜ » en bas de carte).
- **L'incertitude est toujours affichée** : intervalle de prévision sur les graphiques, MAE rappelée dans la synthèse.
- **Aucun modèle n'est choisi par le tableau de bord** : il réutilise les ordres du meilleur SARIMA de la grille de validation (`reports/tableaux/grille_sarima_validation.csv`).
- **Vérification intégrée** : l'onglet Performance recalcule la MAE de test et vérifie qu'elle est identique à celle du rapport (2,3682).

## 6. Limites

1. PortWatch regroupe Los Angeles et Long Beach : les chiffres ne concernent pas Los Angeles seul.
2. Les escales sont déduites de signaux AIS agrégés : un navire mal détecté peut être manqué.
3. Précision moyenne d'environ ±2,4 escales par jour (≈ 24 % du trafic) : utile pour les tendances et les pics, pas pour un chiffre exact.
4. L'intervalle de prévision suppose des erreurs gaussiennes, alors que les escales sont des entiers positifs : c'est une approximation.
5. Au-delà de quelques jours, la prévision tend vers le profil hebdomadaire moyen et ne voit pas les chocs (grève, congestion, fermeture).
6. Le modèle n'a pas été testé en conditions réelles d'exploitation : une bonne performance sur le test ne garantit pas une solution prête pour la production.

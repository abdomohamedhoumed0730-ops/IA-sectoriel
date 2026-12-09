# Plan de soutenance : prévision des escales, port de Los Angeles - Long Beach

Durée visée : 10 minutes d'exposé, 5 minutes de questions.

## 1. Plan de soutenance

| Temps | Partie | Message clé |
|---|---|---|
| 1 min | Contexte et question | Prévoir les escales du lendemain, de la semaine et du mois |
| 1,5 min | Données | 2 895 jours, un seul périmètre (Los Angeles et Long Beach regroupés) |
| 2 min | Analyse | Saisonnalité hebdomadaire, faible persistance du bruit quotidien |
| 2 min | Modèles et comparaison | SARIMA, Random Forest, XGBoost face aux références |
| 1,5 min | Test final et prévisions | MAE de 2,37 sur test ; prévisions utiles sur quelques jours |
| 1 min | Limites et conclusion | Périmètre regroupé, jours fériés non intégrés, horizon limité |

## 2. Diapositives principales

1. **Titre** : prévision du nombre d'escales, port de Los Angeles - Long Beach (IMF PortWatch).
2. **Question métier** : combien de navires demain, dans une semaine, dans un mois ? Quelle décision change selon l'horizon ?
3. **Données** : 2 895 jours du 01/01/2019 au 04/12/2026, une ligne par jour, aucune valeur manquante, aucun doublon, aucun jour absent.
4. **Limite de périmètre** : PortWatch ne sépare pas Los Angeles et Long Beach.
5. **Distribution** : escales entre 1 et 25, moyenne 10,35, médiane 10, écart-type 3,20. Distribution presque symétrique.
6. **Saisonnalité** : moyenne de 10,3 à 11,1 en semaine, 9,3 le samedi et 9,5 le dimanche.
7. **Autocorrélation** : faible (-0,04 à 1 jour, 0,12 à 7 jours). Le bruit quotidien domine.
8. **Méthode** : séparation chronologique 70 / 15 / 15, variables passées seulement, pas de fuite.
9. **Comparaison sur validation** : naïf MAE 3,60 ; moyenne mobile 2,57 ; SARIMA 2,40 ; Random Forest 2,41 ; XGBoost 2,44.
10. **Test final** : SARIMA réentraîné sur train et validation, MAE 2,37, RMSE 3,03, WAPE 23,9 %.
11. **Prévisions 30 jours** : moyenne d'environ 10,4 escales ; intervalle à 80 % large ; apport limité au-delà de quelques jours.
12. **Limites et perspectives** : jours fériés et météo non intégrés, erreurs par horizon à confirmer sur plusieurs origines.
13. **Conclusion** : les modèles battent les références à un jour ; la prévision à long terme reste peu informative.

## 3. Discours oral (version courte)

« Notre question est simple : combien de navires vont faire escale demain, dans une semaine, dans un mois ? Nous avons travaillé uniquement sur les statistiques agrégées de l'IMF PortWatch, sans trajectoires individuelles. Le premier point important, c'est que PortWatch regroupe Los Angeles et Long Beach : nos observations concernent donc les deux ports ensemble.

Les données sont régulières : 2 895 jours sans trou ni doublon. Le nombre d'escales tourne autour de 10 par jour, et il est un peu plus faible le week-end. En revanche, la corrélation d'un jour à l'autre est faible : la série est surtout du bruit autour d'une moyenne, avec une petite saisonnalité hebdomadaire.

Nous avons comparé trois modèles, SARIMA, Random Forest et XGBoost, à deux références simples. Sur validation, les trois modèles font environ 2,4 escales d'erreur moyenne, contre 3,6 pour la veille. SARIMA et Random Forest sont pratiquement à égalité. Nous avons retenu SARIMA, et sur le test final il garde une erreur de 2,37.

Pour les prévisions à 30 jours, le modèle revient vers la moyenne : l'information utile disparaît rapidement. C'est le principal message pour un décideur : une prévision à quelques jours est exploitable, une prévision à un mois sert surtout de niveau de référence.

Les limites sont claires : le périmètre regroupé, l'absence de jours fériés et de météo, et une validation par horizon encore indicative. »

## 4. Questions probables du jury et réponses

**Pourquoi n'avez-vous pas séparé Los Angeles et Long Beach ?**
PortWatch publie une seule entité pour les deux ports. Nous ne pouvons pas les séparer sans source extérieure, que le cadre du sujet exclut. Nous le signalons donc comme limite, sans prétendre que les données ne concernent que Los Angeles.

**Pourquoi SARIMA alors que Random Forest a un résultat presque identique ?**
Sur validation, l'écart de MAE est de 0,01 escale : il n'est pas significatif. Nous retenons SARIMA selon la règle annoncée, la plus faible MAE, mais nous concluons que les deux modèles sont équivalents. Un modèle à base d'arbres serait plus facile à étendre avec de nouvelles variables.

**Pourquoi ne pas utiliser les jours fériés ou la météo ?**
Le cadre méthodologique du projet n'utilise que PortWatch. Les jours fériés et la météo sont des pistes d'amélioration à valider avec l'encadrant. Nous ne les avons pas ajoutés pour ne pas sortir du périmètre.

**Pourquoi exclure l'année des variables du Random Forest ?**
Un arbre ne peut prédire que des valeurs qu'il a vues pendant l'entraînement. Une année nouvelle donnerait donc une prédiction artificielle. Le calendrier interne (jour de la semaine, mois) suffit.

**Votre MAPE est élevé, est-ce un problème ?**
Le MAPE est sensible aux petites valeurs : les escales vont de 1 à 25. Une erreur de 2 navires pèse beaucoup quand la valeur réelle est 4. C'est pour cela que nous ajoutons le WAPE et le MASE, moins sensibles à ce phénomène.

**Comment êtes-vous sûrs qu'il n'y a pas de fuite de données ?**
Toutes les variables explicatives sont calculées à partir des jours précédents, avec un décalage. La séparation est chronologique, et le jeu de test n'a été consulté qu'une fois, après le choix du modèle. Nous avons vérifié, sur un jeu de données fictif, que la moyenne mobile d'un jour ne contient pas la valeur du jour lui-même ; le même code est utilisé sur les vraies données.

**Pourquoi les prévisions sur 30 jours sont-elles presque constantes ?**
Parce que la corrélation d'un jour à l'autre est faible. Au-delà de quelques jours, le meilleur prédicteur disponible est la moyenne de la série. C'est un résultat, pas un défaut du modèle, et il faut le présenter comme tel.

**Votre comparaison par horizon repose sur une seule origine. Est-ce suffisant ?**
Non. Nous la présentons comme indicative. Pour une validation complète, il faudrait répéter l'exercice sur plusieurs dates de départ, ce qui est une perspective claire.

**Les colonnes d'import sont-elles utilisables ?**
Elles sont mesurées le même jour que la cible, donc pas au moment de la prévision. Leurs sommes ne suivent pas une formule simple que nous avons pu identifier : nous les avons écartées des prédicteurs.

**Que se passe-t-il si PortWatch révise ses données ?**
Le pipeline se relance à partir du fichier brut : c'est pour cela que le fichier brut n'est jamais modifié. Une révision implique de relancer le notebook 02, puis le script de modélisation.

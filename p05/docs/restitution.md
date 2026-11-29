# Restitution interactive des avis Appliances

## Objectif et provenance

L’application présente les tendances de notation par produit et les termes caractéristiques extraits des avis. Les calculs distribués de fréquences, DF, TF-IDF et profils mensuels proviennent des trois jobs Java MapReduce. Les résultats MR2 et MR3 sont chargés dans Iceberg; les exports de restitution sont produits par SQL sur ces tables. L’application lit uniquement les fichiers locaux de `p05/serving/` et ne recalcule pas ces statistiques distribuées.

Les produits sont identifiés par `parent_asin`; aucun titre de produit n’est disponible dans les tables de restitution. Aucun identifiant de personne n’est affiché ni exporté.

## Extraits produits

Depuis `p05/`, exécuter une fois par lot :

```bat
scripts\50_export_serving.bat L0
scripts\50_export_serving.bat L1
scripts\50_export_serving.bat L2
scripts\50_export_serving.bat FULL
```

Le script refuse de remplacer un dossier de sortie existant. Pour régénérer un lot, ajouter explicitement `replace`, par exemple `scripts\50_export_serving.bat L1 replace`. Il exécute les requêtes de `sql/50_export_serving.sql`, compare le nombre de lignes de chaque CSV aux comptages Iceberg et affiche les volumes exportés. Les CSV sont écrits en UTF-8 avec en-tête et fins de ligne LF.

Chaque dossier `serving/<RUN>/` contient :

| Fichier | Contenu |
|---|---|
| `products.csv` | `parent_asin, review_count, month_count, first_month, last_month, rating_avg, low_share, neutral_share, high_share` |
| `top_terms.csv` | `parent_asin, rank, term, tf_raw, df, n, tfidf`; dix premiers termes par produit, triés par TF-IDF décroissant puis terme croissant |
| `monthly.csv` | Tous les couples produit-mois présents dans MR3 : `parent_asin, month, review_count, rating_avg, low_count, neutral_count, high_count` |
| `global_monthly.csv` | Volume mensuel global et moyenne pondérée des notes |
| `run_info.json` | Lot, compteurs du journal Iceberg, période, tables sources et date d’export; la description d’échantillonnage est ajoutée lorsqu’elle figure dans le manifeste |

La moyenne d’un produit est pondérée par les volumes mensuels (`SUM(rating_sum) / SUM(review_count)`). Les ratios de classes sont calculés à partir des compteurs MR3. Le Top-10 utilise les scores MR2 sans appliquer le seuil de 20 avis. Les lignes de mois absentes restent absentes dans les exports.

## Lancer l’application

Après la production des extraits, l’environnement d’exécution s’installe et l’application démarre avec :

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
scripts\51_run_app.bat
```

Streamlit et pandas sont épinglés dans `requirements.txt`. Après export, l’application fonctionne sans Docker ni accès direct à Iceberg.

## Lecture de l’interface

Les contrôles de lot, de seuil d’avis, de Top-K, de faible volume mensuel et de série globale se trouvent dans la barre latérale. Le sélecteur de produit est interrogeable et ordonné par volume décroissant. Le seuil d’avis (20 par défaut) filtre uniquement la liste affichée; le sélecteur conserve les produits sous le seuil, accompagnés d’un avertissement de faible effectif.

Pour chaque produit, l’interface montre le nombre d’avis, les mois observés, la moyenne pondérée, les parts et effectifs des classes basse (1–2), neutre (3) et haute (4–5), ainsi que les termes du Top-K. L’évolution mensuelle combine le volume en barres et la moyenne en ligne. Les mois sans avis sont représentés par des lacunes et jamais par des valeurs nulles ajoutées. Les mois de faible volume sont marqués en ambre; ceux qui atteignent le seuil sont en vert. La série globale de moyenne peut être affichée comme référence discrète.

Les séries de sélection affichent les lots et la période disponibles. Les manifestes actuels ne contiennent pas de champ d’échantillonnage; l’interface reprend donc les descriptions documentées des lots : L0 est le jeu fictif, L1 un échantillon déterministe de 1 % des produits, L2 un échantillon de 10 %, et FULL le corpus complet nettoyé. Les taux L1/L2 désignent la sélection des produits avant déduplication.

## Repères d’interprétation

- L’IDF est relatif au corpus Appliances et à sa composition; il ne mesure pas une polarité.
- Les étoiles sont des notes déclarées par les clients, pas une vérité terrain de sentiment.
- Une évolution mensuelle ne démontre pas l’effet d’une action commerciale non documentée.
- Les seuils sont des filtres d’affichage; ils ne modifient pas les extraits.
- Les effectifs affichés sont les comptes qui sous-tendent chaque statistique.

## Provenance et limites

L’expandeur de provenance indique le lot, N, les paramètres d’affichage, les tables sources, la date d’export et la période. Les tables Iceberg utilisent un catalogue Hadoop adapté au cluster pédagogique; les écritures concurrentes ne sont pas coordonnées par un catalogue externe. Le cluster est mono-nœud. Les exports sont des instantanés locaux : ils ne reflètent pas un chargement Iceberg ultérieur tant qu’ils ne sont pas régénérés explicitement.

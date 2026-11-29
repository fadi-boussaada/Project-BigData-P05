# MR3 — Tendances mensuelles des notes : résultats

## 1. Rôle et conception

MR3 calcule, pour chaque couple (produit, mois), le volume d'avis, la somme et la moyenne des notes, ainsi que les effectifs des classes basse (1–2), neutre (3) et haute (4–5).

- **Entrée** : `/p05/silver/<run>/ratings` (`review_key ⇥ parent_asin ⇥ month ⇥ rating`).
- **Clé de regroupement** : `(parent_asin, month)` ; les mois sans avis n'ont aucune clé et ne produisent donc aucune ligne.
- **Mapper** : valide la ligne, le mois `YYYY-MM` et la note entière de 1 à 5 ; émet `(count=1, sum=rating, low, neutral, high)`. Toute ligne invalide est ignorée et compte dans `BAD_RECORDS`.
- **Combiner** : somme les cinq compteurs dans un `StatsWritable`. Il ne calcule jamais de moyenne partielle. Le Combiner et le Reducer ont des types MapReduce compatibles.
- **Reducer** : somme les cinq champs et écrit `parent_asin ⇥ month ⇥ count ⇥ sum ⇥ avg ⇥ low ⇥ neutral ⇥ high`. La moyenne est formatée sur six décimales avec `Locale.ROOT`.
- **Sortie** : `/p05/gold/mr3_product_month/<run>/`, avec un reducer. La sortie HDFS existante n'est jamais écrasée ; Hadoop échoue si elle existe. Suppression explicite : `docker compose -f docker\docker-compose.yml exec -T namenode hdfs dfs -rm -r /p05/gold/mr3_product_month/<RUN>`.

Le parsing, la classification, les additions et le formatage sont dans `RatingStats`, classe sans dépendance Hadoop. `StatsWritable` transporte cinq `long`. Les objets Hadoop sont réutilisés par le Mapper, le Combiner et le Reducer. La moyenne est recalculée à partir de la somme et de l'effectif final.

## 2. Validation

Le contrôle indépendant `scripts/32_check_mr3.py` recalcule les agrégats en Python depuis `ratings.tsv`. Il compare toutes les clés et valeurs, vérifie le manifeste, l'unicité des clés, les classes, les bornes et l'écart de moyenne (tolérance `5e-7`). Le contrôle des périodes vérifie le format `YYYY-MM` et la correspondance complète avec les périodes observées en entrée.

| Run | Avis lus = `reviews_kept` | Couples produit-mois | Somme des effectifs | Écarts Python | Résultat attendu |
|---|---:|---:|---:|---:|---|
| L0 | 12 | 9 | 12 | 0 | Identique aux 9 lignes de `mr3_L0.tsv` et au tableau §5.1 |
| L1 | 20 168 | 6 964 | 20 168 | 0 | Valide |
| L2 | 205 047 | 71 720 | 205 047 | 0 | Valide |
| FULL | 2 105 948 | 723 301 | 2 105 948 | 0 | Valide |

Pour les quatre lots, `BAD_RECORDS` vaut 0 ; aucune ligne invalide n'est présente dans `ratings.tsv`. La somme des trois classes est égale à l'effectif pour chaque ligne, l'effectif est positif, et toutes les moyennes sont entre 1 et 5. Les moyennes recalculées sont dans la tolérance. Les neuf lignes du fichier attendu L0 ont été comparées à la main avec le tableau §5.1 : produits, mois, effectifs, sommes, moyennes et classes concordent exactement.

Le build Maven Java 8 a exécuté cinq tests JUnit : 5 réussis, 0 échec. Ils couvrent les limites des classes, les notes invalides `0`, `6`, `2.5` et `abc`, les mois vides et `2023-13`, le format décimal indépendant de la locale, ainsi qu'un job MapReduce local où février est absent entre janvier et mars. Le contrôle négatif a modifié l'effectif d'une ligne L0 : le vérificateur l'a rejetée.

| Contrôle | Résultat |
|---|---|
| Sorties avec/sans Combiner, L0, L1, L2 et FULL | Identiques octet par octet |
| `python -m unittest tests.test_prepare -v` | 12 tests réussis |

## 3. Mesures d'exécution et effet du Combiner

Exécutions sur le Hadoop pseudo-distribué existant avec un reducer. La durée est l'intervalle entre la soumission et la fin réussie du job, déterminé par les horodatages du journal ; elle inclut le démarrage YARN. La mémoire de crête est donnée pour Mapper puis Reducer, en octets. Les compteurs Map, Combine, Reduce, shuffle, spills et mémoire du tableau proviennent de l'exécution initiale. Les colonnes CPU et durée L0/L1 sont une seule exécution ; celles de L2/FULL sont la médiane de 3 exécutions par configuration.

| Run | Combiner | Map entrée / sortie | Combine entrée / sortie | Reduce entrée / sortie | Shuffle (octets) | Spilled Records | CPU (ms) | Pic mémoire map / reduce (octets) | Durée |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | oui | 12 / 12 | 12 / 9 | 9 / 9 | 510 | 18 | 1 830 | 310 317 056 / 207 040 512 | 43 s |
| L0 | non | 12 / 12 | 0 / 0 | 12 / 9 | 678 | 24 | 2 090 | 310 620 160 / 207 781 888 | 34 s |
| L1 | oui | 20 168 / 20 168 | 20 168 / 6 964 | 6 964 / 6 964 | 424 810 | 13 928 | 2 830 | 311 238 656 / 227 491 840 | 29 s |
| L1 | non | 20 168 / 20 168 | 0 / 0 | 20 168 / 6 964 | 1 230 254 | 40 336 | 3 500 | 315 437 056 / 229 478 400 | 29 s |
| L2 | oui | 205 047 / 205 047 | 205 047 / 71 720 | 71 720 / 71 720 | 4 374 926 | 143 440 | 3 540 | 351 739 904 / 288 681 984 | 18 s |
| L2 | non | 205 047 / 205 047 | 0 / 0 | 205 047 / 71 720 | 12 507 873 | 410 094 | 4 400 | 348 876 800 / 288 243 712 | 19 s |
| FULL | oui | 2 105 948 / 2 105 948 | 2 105 948 / 925 970 | 925 970 / 723 301 | 56 484 176 | 2 777 910 | 13 700 | 359 579 648 / 414 310 400 | 26 s |
| FULL | non | 2 105 948 / 2 105 948 | 0 / 0 | 2 105 948 / 723 301 | 128 462 834 | 6 317 844 | 14 530 | 350 150 656 / 541 626 368 | 26 s |

| Run | Combiner | Durée médiane | CPU médian |
|---|---|---:|---:|
| L2 | oui | 18 s | 3 540 ms |
| L2 | non | 19 s | 4 400 ms |
| FULL | oui | 26 s | 13 700 ms |
| FULL | non | 26 s | 14 530 ms |

Médiane de 3 exécutions par configuration.

Les lignes de compteurs ci-dessus sont celles des journaux Hadoop filtrés. `BAD_RECORDS` n'est pas affiché par Hadoop lorsqu'il reste à zéro ; les sorties contrôlées n'ont aucune ligne rejetée.

## 4. Notes de lecture

- Le Combiner réduit le volume du shuffle de 65,5 % (L1), 65,0 % (L2) et 56,0 % (FULL), ainsi que les enregistrements spillés. Les durées de bout en bout sont dominées par le démarrage de YARN et ne sont pas significativement différentes sur ce cluster à un seul nœud. Chaque timing de L0 et L1 est une seule exécution ; les durées et temps CPU de L2 et FULL sont la médiane de 3 exécutions par configuration.
- Les lignes du Combiner comptent chaque passage sur ses données d'entrée, tandis que `Reduce input records` mesure les valeurs qui arrivent effectivement au Reducer. Les deux compteurs ne sont donc pas interchangeables.
- Une ligne résume une période observée. Une absence de ligne signifie qu'aucun avis de ce produit n'est présent pour ce mois ; elle ne représente pas une moyenne nulle.
- Les classes décrivent les notes attribuées par les clients. Elles ne sont pas une vérité terrain de sentiment textuel.

## 5. Limites

- Hadoop est pseudo-distribué avec un seul reducer ; les chiffres ne prédisent pas directement un déploiement multi-nœuds.
- L0 et L1 n'ont qu'une mesure de durée par configuration. L2 et FULL utilisent la médiane de trois exécutions ; aucune répétition supplémentaire ni intervalle de confiance n'a été calculé.
- Une moyenne mensuelle repose sur des effectifs variables. Le job expose `count` pour permettre de lire cette différence ; il ne filtre pas les mois peu documentés.
- Le jeu L0 prouve le calcul sur neuf groupes, tandis que les lots L1, L2 et FULL valident le passage à l'échelle et la cohérence des sommes. Ces résultats ne corrigent ni le déséquilibre des notes ni les biais de couverture temporelle du corpus.

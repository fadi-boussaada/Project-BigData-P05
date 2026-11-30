# MR2 — Poids TF-IDF par produit : résultats

## 1. Conception

MR2 calcule un poids TF-IDF pour chaque couple produit-terme en prenant le produit comme document.

- **Entrée** : sortie MR1 `/p05/gold/mr1_product_tf/<RUN>/` (`parent_asin, terme, tf_raw`).
- **Mapper** : pour chaque ligne MR1, émet `(term, parent_asin<TAB>tf)`.
- **Schéma entre Mapper et Reducer** :

  | Flux | Type de clé | Type de valeur |
  |---|---|---|
  | Sortie Mapper / entrée Reducer | `Text` (`term`) | `Text` (`parent_asin<TAB>tf`) |

- **Reducer** : Hadoop regroupe toutes les valeurs par terme. Le Reducer copie et met en mémoire la liste des produits et `tf` du terme; elle contient au plus `N` entrées, où `N` est lu dans `counts.N_products_with_tokens` du manifeste silver. `df` est la taille de cette liste, `idf = ln((N + 1) / (df + 1))`, et `tfidf = (1 + ln(tf)) × idf`. Il écrit `parent_asin, term, tf_raw, df, tfidf`.
- **Combiner** : aucun. Chaque couple `(product, term)` apparaît exactement une fois dans la sortie MR1, donc il n'y a aucune valeur locale à fusionner. Les compteurs le confirment sur FULL : `Map output records = Reduce input records = 12,411,730`.
- **Sortie** : `parent_asin, terme, tf_raw, df, tfidf` dans `/p05/gold/mr2_tfidf/<RUN>/`.

## 2. Validation des exports existants

`scripts/22_check_mr2.py` a été relancé sur les exports présents; FULL utilise `--light` (contrôle complet des formules et DF, sans comparaison Python couple par couple MR1/MR2).

| Run | Lignes MR2 / MR1 | Produits / N | Termes DF vérifiés / écarts | Erreur TF-IDF max | Comparaison des couples | Résultat |
|---|---:|---:|---:|---:|---|---|
| L0 | 51 / 51 | 3 / 3 | 42 / 0 | 1,94e-07 | 51 / 51 identiques | valide |
| L1 | 111 078 / 111 078 | 912 / 912 | 12 887 / 0 | 5,00e-07 | 111 078 / 111 078 identiques | valide |
| L2 | 1 226 610 / 1 226 610 | 9 424 / 9 424 | 41 897 / 0 | 5,00e-07 | 1 226 610 / 1 226 610 identiques | valide |
| FULL | 12 411 730 / 12 411 730 | 94 265 / 94 265 | 138 347 / 0 | 5,00e-07 | omise avec `--light` | valide |

Sur chacun des quatre lots, les lignes mal formées, DF incohérents, poids négatifs et violations `df=N => tfidf=0` sont nuls. Les exécutions des quatre vérificateurs locaux ont affiché `RESULTAT : MR2 VALIDE`.

## 3. Mesures MR2 (3 exécutions)

Jobs MR2 sans Combiner, un reducer, exécutés sur le cluster pseudo-distribué. Les sorties temporaires de chaque répétition étaient distinctes. La durée est le temps écoulé autour de `docker compose exec ... hadoop jar`, donc comprend la soumission et le démarrage YARN. Le temps CPU est le compteur Hadoop. Les valeurs répétées des compteurs sont identiques pour les trois exécutions de chaque run.

La première répétition L2 (43,242 s) était une première exécution à froid. La médiane est la mesure à retenir pour chaque configuration.

| Run | Répétition | Durée (s) | CPU (ms) | Map entrée / sortie | Reduce entrée / sortie | Shuffle (octets) | Spilled Records | Pic mémoire physique Map / Reduce (octets) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L2 | 1 | 43,242 | 8 690 | 1 226 610 / 1 226 610 | 1 226 610 / 1 226 610 | 27 045 777 | 2 453 220 | 349 872 128 / 399 343 616 |
| L2 | 2 | 25,499 | 8 060 | 1 226 610 / 1 226 610 | 1 226 610 / 1 226 610 | 27 045 777 | 2 453 220 | 352 575 488 / 398 589 952 |
| L2 | 3 | 24,591 | 8 670 | 1 226 610 / 1 226 610 | 1 226 610 / 1 226 610 | 27 045 777 | 2 453 220 | 348 200 960 / 398 188 544 |
| FULL | 1 | 77,524 | 76 610 | 12 411 730 / 12 411 730 | 12 411 730 / 12 411 730 | 273 700 472 | 37 235 190 | 357 044 224 / 549 089 280 |
| FULL | 2 | 80,501 | 72 100 | 12 411 730 / 12 411 730 | 12 411 730 / 12 411 730 | 273 700 472 | 37 235 190 | 357 097 472 / 552 665 088 |
| FULL | 3 | 68,901 | 76 490 | 12 411 730 / 12 411 730 | 12 411 730 / 12 411 730 | 273 700 472 | 37 235 190 | 360 742 912 / 552 448 000 |

| Run | Durée médiane (s) | CPU médian (ms) |
|---|---:|---:|
| L2 | 25,499 | 8 670 |
| FULL | 77,524 | 76 490 |

Médiane de 3 exécutions par run. Les variations de durée, notamment sur L2, montrent le poids du démarrage YARN sur ce cluster; ces mesures seules ne permettent pas d'affirmer un gain de vitesse lié à un Combiner. MR2 n'en utilise pas.

## 4. Mesure de skew avec deux reducers

Pour FULL, une exécution par job avec `-D mapreduce.job.reduces=2` a mesuré les sorties par part-file. Les tailles proviennent de `hdfs dfs -du` (octets logiques); les lignes ont été comptées dans chaque part-file. Le tableau donne la durée de cette exécution à deux reducers et la part des lignes attribuée à chaque reducer.

| Job | Durée à 2 reducers (s) | Part-file | Lignes | Part des lignes | Octets |
|---|---:|---|---:|---:|---:|
| MR2 | 129,274 | `part-r-00000` | 6 421 186 | 51,7 % | 218 836 837 |
| MR2 | 129,274 | `part-r-00001` | 5 990 544 | 48,3 % | 204 570 515 |
| MR3 | 38,783 | `part-r-00000` | 361 820 | 50,0 % | 13 898 407 |
| MR3 | 38,783 | `part-r-00001` | 361 481 | 50,0 % | 13 885 483 |

Les références à un reducer sont les médianes FULL existantes : MR2 77,5 s et MR3 26 s. Deux reducers ont été plus lents ici : MR2 a pris 129 s contre 77 s avec un reducer, sur cette seule exécution à deux reducers. **Hypothèse** : avec une mémoire YARN de 2 048 Mo, un seul reducer environ peut s'exécuter à la fois, ce qui limite l'intérêt d'en lancer deux. Le partitionneur par défaut `HashPartitioner` est conservé; aucun partitionneur personnalisé n'est ajouté. La répartition est équilibrée dans les mesures à deux reducers présentées ici. L'équilibrage n'a été mesuré qu'avec deux reducers et la taille des listes par terme n'a pas été mesurée.

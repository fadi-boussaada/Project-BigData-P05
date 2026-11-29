# MR1 — Fréquence des termes par produit : résultats

## 1. Rôle et conception

MR1 calcule, pour chaque couple (produit, terme), le nombre brut d'occurrences `tf_raw` dans l'ensemble des avis du produit (le « document » est le produit).

- **Entrée** : `/p05/silver/<run>/tokens` (`review_key ⇥ parent_asin ⇥ tokens`).
- **Mapper** : pour chaque token, émet `((parent_asin ⇥ token), 1)`. Les lignes mal formées sont ignorées et comptées (`BAD_LINES`).
- **Combiner** : même classe que le Reducer (addition associative et commutative, types d'entrée et de sortie identiques).
- **Reducer** : somme des valeurs ; sortie `parent_asin ⇥ terme ⇥ tf_raw` dans `/p05/gold/mr1_product_tf/<run>/`.
- **Exécution** : Java 8 (imposé par le Hadoop 3.3.6 du cluster), un reducer, Combiner activable par `-Dp05.mr1.combiner=false`.

## 2. Validation

Contrôles réalisés par `scripts/12_check_mr1.py` :

1. la somme de tous les `tf_raw` est égale à `tokens_total` du manifest du run silver ;
2. comparaison couple par couple avec un recalcul Python indépendant depuis `tokens.tsv` (L0, L1, L2) ;
3. aucune ligne mal formée, aucun `tf <= 0`.

| Run | Avis (lignes tokens) | Couples (produit, terme) | Somme des tf = tokens_total | Écarts vs référence Python |
|---|---:|---:|---:|---|
| L0 | 12 | 51 | 72 | 0 (valeurs vérifiées aussi à la main sur TOY_A) |
| L1 | 20 125 | 111 078 | 332 650 | 0 |
| L2 | 204 741 | 1 226 610 | 3 960 757 | 0 |
| FULL | 2 102 875 | 12 411 730 | 40 114 167 | non comparé couple par couple (mémoire) ; somme et format vérifiés |

Les sorties avec et sans Combiner ont passé les mêmes contrôles. `BAD_LINES` n'apparaît dans aucun run (compteur jamais incrémenté, donc 0).

## 3. Effet du Combiner

Une exécution par configuration, sur le cluster pseudo-distribué (un NodeManager, YARN 2 048 Mo, map 512 Mo, reduce 1 024 Mo, un reducer). Les durées sont lues dans le journal (soumission → fin du job) et incluent le démarrage de YARN.

| Run | Reduce input records (sans → avec) | Réduction | Shuffle, octets (sans → avec) | Réduction | Spilled Records (sans → avec) | Durée (sans → avec ; L2/FULL : médiane de 3 exécutions) | CPU, ms (sans → avec ; L2/FULL : médiane de 3 exécutions) |
|---|---|---:|---|---:|---|---|---|
| L1 | 332 650 → 111 078 | −66,6 % | 7 838 051 → 2 662 685 | −66,0 % | 665 300 → 222 156 | 17 s → 17 s | n.d. |
| L2 | 3 960 757 → 1 475 639 | −62,7 % | 93 168 815 → 35 323 039 | −62,1 % | 11 882 271 → 4 426 917 | 28 s → 25 s | 13 310 → 12 640 |
| FULL | 40 114 167 → 16 418 806 | −59,1 % | 943 527 224 → 392 481 779 | −58,4 % | 120 342 501 → 56 064 956 | 153 s → 85 s | 244 520 → 152 820 |

Lecture :

- Le Combiner réduit le volume transféré au Reducer d'environ 60 % ; l'effet sur le temps (≈ −20 % sur L2 et FULL) est visible dès que les données dépassent quelques Mo, et nul sur L1 où le démarrage de YARN domine.
- Le taux de réduction diminue quand le volume croît : plusieurs maps et plusieurs spills produisent des cumuls partiels d'un même couple que seul le Reducer fusionne (pour FULL, 16,4 M enregistrements entrent au Reducer pour 12,4 M couples distincts).
- Les compteurs `Combine input/output records` ne doivent pas servir de mesure sur FULL : le Combiner est appelé à chaque spill puis de nouveau à la fusion finale des spills, et les enregistrements sont comptés à chaque passage (63,3 M en entrée pour 40,1 M émis par le Mapper). La mesure fiable est `Reduce input records`.
- Chaque configuration n'a été exécutée qu'une fois ; les durées sont indicatives.

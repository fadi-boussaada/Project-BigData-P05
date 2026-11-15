# Rapport de la Semaine 2 — Infrastructure, bronze, préparation silver, test Iceberg

**Projet P05 — Analyse distribuée des avis clients et des tendances**
ISIMa — Mastère 1 IA & DS — Big Data — 2026/2027
**Groupe :** …………………… · **Livrable :** Semaine 2 (HDFS bronze, préparation, règles NLP, installation)

---

## 1. Objectifs de la semaine

Mettre en place Hadoop (HDFS et YARN), archiver le fichier brut dans la zone bronze, produire les données silver (textes tokenisés et notes datées) avec des règles de préparation versionnées, et valider la compatibilité entre Hadoop et Apache Iceberg.

## 2. Environnement

| Élément | Valeur |
|---|---|
| Poste | Intel Core i5-11400H, 8 Go de RAM (7,7 Go utilisables) |
| Docker | 29.9.2 ; mémoire de WSL2 limitée à 5 Go |
| Hadoop | image `apache/hadoop:3.3.6`, mode pseudo-distribué : 1 NameNode, 1 DataNode, 1 ResourceManager, 1 NodeManager (réplication 1) |
| Réglage mémoire | tas des démons de 384 à 512 Mo ; YARN : 2 Go au total, conteneurs de 512 Mo (map) et 1 Go (reduce) |
| Spark / Iceberg | `apache/spark:3.5.3`, `iceberg-spark-runtime-3.5_2.12:1.6.1` (Spark utilisé uniquement pour l'intégration Iceberg) |

Fichiers : `docker/docker-compose.yml`, `docker/hadoop.env`.

**Validation de Hadoop.** Un job MapReduce d'exemple (`pi`) s'exécute avec succès sur YARN (27,7 s, aucune erreur de shuffle, pic de mémoire physique d'environ 830 Mo).

## 3. Zone bronze (HDFS)

Le fichier `Appliances.jsonl.gz` (257,7 Mo) et son manifeste `MANIFEST_download.json` sont déposés dans `/p05/bronze/`.

**Contrôle d'intégrité.** La somme SHA-256 calculée sur le fichier relu depuis HDFS est `150f209befceaa6f837abc997065b2d251034bbbda19bebc4ad56dac779730c2`, identique à celle du manifeste de téléchargement : le bronze est une copie exacte de la source. Après arrêt puis redémarrage des conteneurs, les deux fichiers sont toujours présents.

## 4. Règles de préparation (versionnées, v0.1)

Paramètres dans `config/prep_params.json`, stop words anglais dans `config/stopwords_en.txt` (150 mots, sans `no` ni `not`). Chaque exécution enregistre les empreintes de ces deux fichiers dans son manifeste.

| Règle | Choix | Justification |
|---|---|---|
| Validation | JSON valide, `parent_asin` présent, note dans [1,5], timestamp en millisecondes décodable, titre ou texte non vide ; rejets comptés par motif | cahier des charges §6.4 |
| Déduplication | clé = empreinte BLAKE2b de 128 bits de `user_id`, `parent_asin`, `asin`, `timestamp`, `text` ; première occurrence conservée ; contrôle de collision par une seconde empreinte indépendante | deux avis identiques sur tous ces champs, à la milliseconde, sont des copies techniques ; l'ajout de la date évite de supprimer deux avis réels de même texte |
| Avis à texte vide | conservé si le titre est non vide ; tokens issus du titre et du texte | la note et la date restent valides pour MR3 |
| Négations | `n't` converti en `not` (cas spéciaux `can't`, `won't`, `cannot`, `shan't`, `ain't`) ; `no` et `not` conservés | une négation change le sens d'un terme |
| Tokens | Unicode NFKC, minuscules, lettres `[a-z]+` uniquement (les chiffres disparaissent), stop words retirés, mots de moins de 3 lettres retirés (sauf `no`, `not`) | réduction du bruit lexical |
| Avis sans token | conservé dans `ratings.tsv` (utile à MR3), absent de `tokens.tsv` | ne pas fausser les volumes mensuels |
| Écrasement | refusé : un run existant n'est jamais remplacé | traçabilité (cahier des charges §8.4) |

**Limites assumées.** Les termes de deux lettres (`tv`, `ac`) et les caractères non latins sont écartés ; la déduplication ne détecte pas un même texte publié par le même utilisateur à deux dates différentes ; il n'y a pas de lemmatisation.

**Formats silver.**
- `tokens.tsv` : `review_key` ⇥ `parent_asin` ⇥ tokens séparés par des espaces (entrée de MR1).
- `ratings.tsv` : `review_key` ⇥ `parent_asin` ⇥ `YYYY-MM` ⇥ note (entrée de MR3).
- `rejects.jsonl` : échantillon des lignes rejetées (`user_id` masqué) ; `manifest.json` : paramètres, empreintes SHA-256 et compteurs.

Code : `scripts/05_prepare_silver.py` ; tests automatisés : `tests/test_prepare.py` (12 tests : négations, ponctuation, nombres, mots courts, rejets T01, doublons, avis sans token, dates anciennes, refus d'écrasement).

## 5. Résultats de la préparation

| | L0 (jouet) | L1 (1 %) | L2 (10 %) | **Corpus complet** |
|---|---|---|---|---|
| Lignes lues | 15 | 20 346 | 207 351 | 2 128 605 |
| Lignes rejetées | 3 (attendues) | 0 | 0 | 0 |
| Doublons supprimés | 0 | 178 | 2 304 | 22 657 (1,06 %) |
| Collisions de clé | 0 | 0 | 0 | 0 |
| Avis conservés | 12 | 20 168 | 205 047 | 2 105 948 |
| dont avis avec tokens | 12 | 20 125 | 204 741 | 2 102 875 |
| Avis sans token | 0 | 43 | 306 | 3 073 (0,15 %) |
| Tokens au total | 72 | 332 650 | 3 960 757 | 40 114 167 (≈ 19 par avis) |
| **N** (produits avec tokens) | 3 | 912 | 9 424 | **94 265** |

**Cohérence.** Le nombre de doublons du corpus complet (22 657) est identique à celui de l'audit de schéma de la Semaine 1, obtenu avec une empreinte et un programme indépendants. Les avis conservés (2 105 948) valent exactement 2 128 605 − 22 657. Pour chaque lot, avis conservés − avis sans token = avis avec tokens.

**Valeur de N.** Parmi les 94 319 produits du corpus, 54 n'ont aucun avis exploitable pour le texte (par exemple des avis réduits à « ok »). Ils restent dans les notes mensuelles (MR3) mais n'entrent pas dans le TF-IDF : `N` = **94 265** pour MR2, conformément au cahier des charges §8.2.

**Chargement HDFS.** Les trois lots sont déposés sous `/p05/silver/<run>/tokens/`, `/p05/silver/<run>/ratings/` et `manifest.json`. Les nombres de lignes relus depuis HDFS sont identiques à ceux du manifeste (corpus complet : 2 102 875 lignes de tokens, 2 105 948 de notes ; tailles 337,7 Mo et 112,5 Mo).

## 6. Compatibilité Hadoop / Iceberg

Un script Spark SQL (`scripts/07_iceberg_compat.bat`, `sql/00_compat_test.sql`) utilise un catalogue Iceberg de type Hadoop dont l'entrepôt est `hdfs://namenode:8020/p05/warehouse`. Il crée une table de test, y insère trois lignes, les relit et liste les snapshots : trois lignes retournées, comptage égal à 3, un snapshot de type `append`. La combinaison Hadoop 3.3.6, Spark 3.5.3 et Iceberg 1.6.1 est donc fonctionnelle ; ces versions sont figées.

## 7. Difficultés rencontrées

- **Montage en lecture seule :** l'image Hadoop modifie les droits du dossier `/data` au démarrage ; le dossier source est donc monté sous `/source`.
- **HDFS vide après un redémarrage :** le NameNode était reformaté à chaque démarrage, car la variable `ENSURE_NAMENODE_DIR` désignait un répertoire inexistant (`/tmp/hadoop-root/...`) au lieu du répertoire réel (`/tmp/hadoop-hadoop/...`). Après correction, les fichiers survivent à un arrêt puis à un redémarrage (`docker compose stop` / `start`). La commande `docker compose down` supprime toujours les données HDFS, qui se rechargent avec les scripts fournis.
- **Plage des timestamps :** un premier seuil de détection de l'unité (10¹²) rejetait à tort un avis d'octobre 2000 ; le seuil est maintenant 10¹¹, et un test automatisé couvre ce cas.

## 8. Livrables de la Semaine 2

Configuration Docker, scripts `05_prepare_silver.py`, `06_upload_silver.bat` et `07_iceberg_compat.bat`, fichiers de règles, tests, manifestes de chaque run, silver sur HDFS pour L0 (local), L1, L2 et le corpus complet, et le présent rapport.

## 9. Plan de la Semaine 3

Projet Java Maven du job **MR1** (fréquences `(produit, terme)`) avec Combiner, tests sur le corpus jouet puis sur L1, schéma Mapper/Reducer, validation des sommes de fréquences.

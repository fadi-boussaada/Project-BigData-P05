# P05 — Analyse distribuée des avis Appliances

## Objectif et architecture

Le projet transforme les avis Amazon Appliances en indicateurs reproductibles par produit et par mois. La zone **bronze** conserve le fichier source téléchargé; la préparation Python produit la zone **silver** nettoyée. Les statistiques distribuées sont calculées exclusivement par les jobs Java MapReduce : MR1 compte les termes par produit, MR2 calcule TF-IDF, MR3 agrège les notes par mois. Les résultats sont chargés dans les tables Iceberg **gold**; Spark SQL sert au chargement, au contrôle et aux requêtes, et ne recalcule pas ces statistiques. L’application lit les exports locaux de restitution.

![Architecture](docs/diagrams/architecture.png)

Les identifiants personnels ne sont ni affichés ni exportés. Le jeu Amazon n'est pas redistribué avec le dépôt.

Jeu source : Amazon Reviews 2023, catégorie Appliances (McAuley Lab, UC San Diego), d'après `data/source/MANIFEST_download.json`.

## Versions du banc de démonstration

| Composant | Version relevée |
|---|---|
| Windows | 11, build 10.0.26300.9974 |
| Docker Desktop / Engine / Compose | 4.97.0 / 29.9.2 / 5.6.1 |
| WSL2 | mémoire 5 Go, 4 processeurs, swap 4 Go (`.wslconfig`) |
| Python / pip | 3.12.7 / 24.2 |
| Hadoop | 3.3.6 (conteneurs), Java 8u212 pour les jobs |
| Maven | 3.9.9, image `maven:3.9.9-eclipse-temurin-8` |
| Spark / Iceberg | 3.5.3 / 1.6.1 |
| Java local de Spark | 11.0.24 |
| Streamlit / pandas | 1.50.0 / 2.2.3 |

## Prérequis

- Windows 11, Docker Desktop avec moteur Linux et WSL2 activés.
- Docker Desktop alloué avec au moins 5 Go de mémoire. Exemple `%USERPROFILE%\.wslconfig` :

```ini
[wsl2]
memory=5GB
processors=4
swap=4GB
```

- Python 3.12, Git Bash ou Bash dans WSL (pour `01_download.sh`), connexion Internet pour le téléchargement initial.
- Depuis `C:\P05-Amazon-Reviews\p05`, les scripts `.bat` appellent Docker Compose avec `exec -T`. Démarrer le cluster par `docker compose -f docker\docker-compose.yml up -d`.
- Ne pas utiliser `docker compose down` : les données HDFS résident dans les conteneurs sans volume persistant. Pour arrêter les services tout en gardant leur système de fichiers, utiliser `docker compose -f docker\docker-compose.yml stop`.

## Carte du dépôt

| Chemin | Rôle |
|---|---|
| `config/` | Paramètres de préparation et stop words versionnés |
| `data/toy/` | Jeu fictif L0; les corpus téléchargés et lots préparés sont locaux |
| `exploration/` | Exploration et outils de préparation amont |
| `mr/mr1-tf/`, `mr/mr2-tfidf/`, `mr/mr3-trends/` | Trois modules Java MapReduce et tests Maven |
| `scripts/` | Téléchargement, préparation, exécutions, vérificateurs et exports |
| `sql/` | DDL Iceberg, contrôles, requêtes et extraction de restitution |
| `tests/expected/` | Sorties de référence L0 indépendantes |
| `app/`, `serving/` | Application Streamlit et extraits locaux |
| `docs/` | Architecture, résultats, traçabilité et restitution |

## Reproduction depuis un dépôt propre

Les commandes suivantes sont à lancer dans PowerShell depuis `C:\P05-Amazon-Reviews\p05`, sauf l'étape de téléchargement qui appelle Bash. Le téléchargement réel est volumineux; conserver son manifeste et contrôler l'empreinte avant la préparation.

1. Télécharger le corpus et son manifeste de provenance :

```powershell
bash scripts/01_download.sh data/raw
Get-FileHash data/raw/Appliances.jsonl.gz -Algorithm SHA256
```

Comparer le SHA-256 à l'entrée `Appliances.jsonl.gz` dans `data/raw/MANIFEST_download.json`. Ne pas publier ni commiter `data/raw/`.

2. Créer L1 et L2 de manière déterministe puis préparer les données silver :

```powershell
python scripts/03_make_sample.py data/raw/Appliances.jsonl.gz --rate 0.01 --salt p05-v1 --out data/samples/dev_1pct.jsonl.gz
python scripts/03_make_sample.py data/raw/Appliances.jsonl.gz --rate 0.10 --salt p05-v1 --out data/samples/val_10pct.jsonl.gz
python scripts/05_prepare_silver.py data/toy/toy_reviews.jsonl.gz --out-root data/silver --run-id L0
python scripts/05_prepare_silver.py data/samples/dev_1pct.jsonl.gz --out-root data/silver --run-id L1
python scripts/05_prepare_silver.py data/samples/val_10pct.jsonl.gz --out-root data/silver --run-id L2
python scripts/05_prepare_silver.py data/raw/Appliances.jsonl.gz --out-root data/silver --run-id FULL
```

La préparation refuse d'écraser un répertoire de run existant. Les manifestes sont la source des compteurs; `scripts/manifest_get.py` permet de lire une valeur sans recopier le nombre à la main. Pour l'audit de schéma : `python scripts/02_audit_schema.py data/raw/Appliances.jsonl.gz --out reports/audit_schema.json`.

3. Démarrer Hadoop, construire les jars et transférer un run :

```powershell
docker compose -f docker\docker-compose.yml up -d
docker compose -f docker\docker-compose.yml exec -T namenode hdfs dfs -mkdir -p /p05/bronze
docker compose -f docker\docker-compose.yml exec -T namenode hdfs dfs -put /project/data/raw/Appliances.jsonl.gz /p05/bronze/
scripts\10_build_mr1.bat
scripts\20_build_mr2.bat
scripts\30_build_mr3.bat
scripts\06_upload_silver.bat L1
```

Construire les jars avant les jobs. L'upload refuse un chemin HDFS déjà présent. Refaire cette étape pour le run voulu.

Le montage `/project` du cluster est lié au checkout qui a créé les conteneurs. Exécuter les scripts depuis ce checkout.

4. Exécuter MR1, puis MR2, et MR3; contrôler chaque sortie :

```powershell
scripts\11_run_mr1.bat L1
python scripts\12_check_mr1.py data\silver\L1 data\gold_check\mr1_L1.tsv
scripts\21_run_mr2.bat L1
python scripts\22_check_mr2.py data\silver\L1 data\gold_check\mr1_L1.tsv data\gold_check\mr2_L1.tsv
scripts\31_run_mr3.bat L1
python scripts\32_check_mr3.py data\silver\L1 data\gold_check\mr3_L1.tsv
```

MR2 dépend de MR1; MR3 traite les notes indépendamment. Chaque job écrit sous `/p05/gold/` et Hadoop refuse une destination existante. Les sorties de validation ne sont pas écrasées automatiquement.

5. Charger, vérifier, interroger et exporter :

```powershell
scripts\40_load_iceberg.bat L1
python scripts\41_check_iceberg.py L1
scripts\42_run_queries.bat L1
scripts\50_export_serving.bat L1
```

`replace` est une option explicite du chargeur pour recharger les partitions d'un run; l'export refuse également un dossier existant sans option `replace`.

6. Installer et lancer l'interface, puis lancer la suite automatisée :

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
scripts\51_run_app.bat
scripts\98_run_tests.bat
scripts\90_run_pipeline.bat L1 --sequential
```

L'orchestrateur `90_run_pipeline` vérifie silver et HDFS, construit les jars manquants, exécute MR1 et MR3 séquentiellement par défaut (ou en parallèle avec `--parallel`), puis MR2, les contrôles, le chargement Iceberg, les requêtes et l'export. Sur T06_L1, les exécutions uniques ont duré 293 s en parallèle et 239 s en séquentiel; MR1 a duré 73 s en parallèle contre 31 s en séquentiel, dans un contexte de contention YARN avec 2 Go. Ces mesures uniques décrivent ce run et ce cluster, sans constituer une tendance générale. `--replace` autorise le remplacement des sorties de ce run. Les journaux horodatés et `run_summary.json` sont écrits dans `logs/<RUN>/`. L'application utilise `p05/serving/<RUN>/` local et n'a donc pas besoin de Docker après export.

## Résultats de référence

| Run | Avis conservés | Avis avec tokens | Tokens | Produits avec tokens N | Couples MR1/MR2 | Couples produit-mois MR3 |
|---|---:|---:|---:|---:|---:|---:|
| L0 | 12 | 12 | 72 | 3 | 51 | 9 |
| L1 | 20 168 | 20 125 | 332 650 | 912 | 111 078 | 6 964 |
| L2 | 205 047 | 204 741 | 3 960 757 | 9 424 | 1 226 610 | 71 720 |
| FULL | 2 105 948 | 2 102 875 | 40 114 167 | 94 265 | 12 411 730 | 723 301 |

## Dépannage et limites

- Si Docker ne répond pas, démarrer Docker Desktop et vérifier `docker info`. Les commandes Hadoop utilisent le service `namenode`; `exec -T` est nécessaire pour éviter l'allocation d'un pseudo-terminal dans les scripts.
- Exécuter les `.bat` depuis `p05`. Chaque script définit `DCF` à partir de son propre emplacement.
- Hadoop refuse les répertoires de sortie existants. Choisir un nouvel identifiant de run ou supprimer explicitement uniquement la sortie temporaire visée après vérification.
- Une allocation mémoire Docker insuffisante peut arrêter le conteneur YARN ou Spark. La configuration WSL2 documentée est celle du banc de démonstration.
- L'indice « Gordon » des journaux du cluster est informatif et peut être ignoré.
- Le cluster est pseudo-distribué et mono-nœud; les performances ne prédisent pas celles d'un cluster multi-nœuds. Les durées incluent le démarrage des tâches YARN/Spark.
- Les notes sont des évaluations déclarées, pas une vérité terrain de sentiment. Les périodes sans avis sont absentes et ne sont pas remplacées par des zéros. Le catalogue Hadoop Iceberg ne coordonne pas des écritures concurrentes via un catalogue externe.
- Les données Amazon ne sont pas redistribuées. Ne jamais afficher ou exporter `user_id`.

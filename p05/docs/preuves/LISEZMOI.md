# Preuves d'exécution

Extraits des journaux et sorties produits par les exécutions décrites dans le rapport. Les journaux complets restent locaux.

| Fichier | Ce qu'il montre |
| --- | --- |
| hdfs_zones.txt | Organisation des zones bronze, silver et gold sur HDFS |
| hdfs_tailles_fsck.txt | Tailles des zones et état du système de fichiers (sain, réplication 1, aucun bloc manquant ou corrompu) |
| logs/mr1_perf_FULL_with_r1.log | Exécution de MR1 sur FULL avec Combiner |
| logs/mr3_FULL.log, logs/mr3_L0.log | Exécutions de MR3 sur FULL et sur le jeu fictif |
| logs/iceberg_load_FULL.log | Chargement des tables Iceberg pour FULL |
| logs/iceberg_checks_FULL.log, logs/iceberg_checks_L0.log | Contrôles des tables Iceberg |
| logs/iceberg_queries_L0.log, logs/q1_L0.tsv, logs/q2_L0.tsv | Requêtes sur le jeu fictif |
| logs/q3_FULL.tsv | Parts des classes de notes sur FULL |
| logs/q4_snapshots_FULL.tsv | Historique des snapshots Iceberg |
| logs/iceberg_nf07_hash_verify.log | Vérification des empreintes de provenance |
| captures/ | Captures des interfaces YARN et HDFS |
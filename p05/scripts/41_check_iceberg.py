#!/usr/bin/env python3
"""Verify per-run Iceberg counts and invariants against HDFS and the manifest."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

from iceberg_spark import ROOT, run_sql


def manifest_value(run, key):
    path = ROOT / "data" / "silver" / run / "manifest.json"
    return int(subprocess.check_output(
        [sys.executable, str(ROOT / "scripts" / "manifest_get.py"), str(path), f"counts.{key}"],
        text=True).strip())


def _hdfs_count(path):
    command = ["docker", "compose", "-f", str(ROOT / "docker" / "docker-compose.yml"),
               "exec", "-T", "namenode", "bash", "-o", "pipefail", "-c",
               f"hdfs dfs -cat {path} | wc -l"]
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"HDFS line count failed for {path}: {result.stderr.strip()}")
    return int(result.stdout.strip())


def parse_markers(stdout):
    markers = {}
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("CHECK|"):
            continue
        fields = line.split("|")
        if len(fields) >= 3:
            markers[fields[1]] = dict(field.split("=", 1) for field in fields[2:] if "=" in field)
    return markers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--negative-control", action="store_true",
                        help="intentionally add one to the expected review count")
    args = parser.parse_args()
    run = args.run
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run):
        parser.error("run must match [A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    reviews_kept = manifest_value(run, "reviews_kept")
    if args.negative_control:
        reviews_kept += 1
        print(f"NEGATIVE_CONTROL|expected_reviews_kept={reviews_kept}|intentional_offset=1")
    reviews_with_tokens = manifest_value(run, "reviews_with_tokens")
    tokens_total = manifest_value(run, "tokens_total")
    n_products = manifest_value(run, "N_products_with_tokens")
    counts = {
        "SRC_RATINGS": _hdfs_count(f"/p05/silver/{run}/ratings/ratings.tsv"),
        "SRC_WORD_ROWS": _hdfs_count(f"/p05/silver/{run}/tokens/tokens.tsv"),
        "SRC_MR2": _hdfs_count(f"/p05/gold/mr2_tfidf/{run}/part-r-*"),
        "SRC_MR3": _hdfs_count(f"/p05/gold/mr3_product_month/{run}/part-r-*"),
    }
    variables = {
        "RUN": run, "N": n_products, "REVIEWS_KEPT": reviews_kept,
        "TEXT_REVIEWS": reviews_with_tokens, "WORDS_TOTAL": tokens_total,
        **counts,
    }
    result, _, _ = run_sql("20_checks.sql", variables, f"checks_{run}")
    if result.returncode:
        print("RESULTAT: ICEBERG NON VALIDE")
        return result.returncode

    markers = parse_markers(result.stdout)
    failures = []

    def require(label, condition):
        print(f"CHECK_RESULT|{label}|{'OK' if condition else 'ECART'}")
        if not condition:
            failures.append(label)

    expected_manifest = {"ratings": reviews_kept, "tokens": reviews_with_tokens}
    for name in ("ratings", "tokens", "product_terms", "product_month_metrics"):
        values = markers.get(name)
        if values is None:
            require(f"{name}: marqueur Spark présent", False)
            continue
        source = int(values["source"])
        iceberg = int(values["iceberg"])
        manifest_ok = name not in expected_manifest or (
            int(values["manifest"]) == expected_manifest[name] and source == expected_manifest[name])
        print(f"COUNT|{name}|expected={values.get('manifest', source)}|source={source}|iceberg={iceberg}")
        require(f"{name}: Iceberg == source HDFS == manifest (si applicable)",
                source == iceberg and manifest_ok)

    total = markers.get("rating_sum", {})
    print(f"COUNT|sum_review_count|expected={reviews_kept}|iceberg={total.get('iceberg', 'MISSING')}")
    require("somme review_count == reviews_kept",
            total.get("manifest") == str(reviews_kept) and total.get("iceberg") == str(reviews_kept))

    products = markers.get("distinct_products", {})
    print(f"COUNT|distinct_products|expected={n_products}|iceberg={products.get('iceberg', 'MISSING')}")
    require("produits distincts == N du manifest",
            products.get("manifest_n") == str(n_products) and products.get("iceberg") == str(n_products))

    invariant = markers.get("invariants", {})
    invariant_keys = ("df_gt_n", "null_ratings", "null_tokens", "null_terms", "null_months",
                      "null_run_log", "bad_avg", "bad_classes")
    require("aucun df > n, NULL ou invariant de notes invalide",
            all(invariant.get(key) == "0" for key in invariant_keys))
    print("INVARIANTS|" + "|".join(f"{key}={invariant.get(key, 'MISSING')}" for key in invariant_keys))

    l0 = markers.get("L0_EXCEPT")
    if run == "L0":
        keys = ("mr2_actual_only", "mr2_expected_only", "mr3_actual_only", "mr3_expected_only")
        require("EXCEPT dans les deux sens MR2/MR3 L0",
                l0 is not None and all(l0.get(key) == "0" for key in keys))
        print("L0_EXCEPT|" + "|".join(f"{key}={l0.get(key, 'MISSING')}" for key in keys))

    print("RESULTAT:", "ICEBERG VALIDE" if not failures else "ICEBERG NON VALIDE")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

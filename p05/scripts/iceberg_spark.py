#!/usr/bin/env python3
"""Shared Spark SQL + Iceberg launcher using the project compatibility settings."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.6.1"


def run_sql(sql_file, variables, label, init_file=None):
    output_dir = ROOT / "data" / "gold_check"
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / f"iceberg_{label}.log"
    command = [
        "docker", "run", "--rm", "--network", "docker_default",
        "-v", f"{ROOT}:/project", "apache/spark:3.5.3",
        "/opt/spark/bin/spark-sql", "--driver-memory", "1g",
        "--conf", "spark.jars.ivy=/tmp/.ivy",
        "--packages", PACKAGE,
        "--conf", "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        "--conf", "spark.sql.catalog.p05=org.apache.iceberg.spark.SparkCatalog",
        "--conf", "spark.sql.catalog.p05.type=hadoop",
        "--conf", "spark.sql.catalog.p05.warehouse=hdfs://namenode:8020/p05/warehouse",
        "--conf", "spark.hadoop.dfs.replication=1",
        "--conf", "spark.sql.shuffle.partitions=8",
    ]
    for key, value in variables.items():
        command.extend(["--hivevar", f"{key}={value}"])
    command.append("-S")
    if init_file:
        command.extend(["-i", f"/project/sql/{init_file}"])
    command.extend(["-f", f"/project/sql/{sql_file}"])

    started = time.perf_counter()
    result = subprocess.run(command, cwd=str(ROOT), text=True, capture_output=True)
    elapsed = time.perf_counter() - started
    log_path.write_text(result.stdout + "\n--- STDERR ---\n" + result.stderr, encoding="utf-8")

    query_markers = ("Q1|", "Q2|", "Q3|", "Q4S|", "Q4H|")
    printed = {marker: 0 for marker in query_markers}
    for line in result.stdout.splitlines():
        cleaned = line.strip()
        if cleaned.startswith("CHECK|"):
            print(cleaned)
        else:
            for marker in query_markers:
                if cleaned.startswith(marker) and printed[marker] < 5:
                    print(cleaned)
                    printed[marker] += 1
                    break
    if result.returncode:
        for line in result.stderr.splitlines():
            if any(word in line.lower() for word in ("error", "exception", "failed", "caused by")):
                print(line.strip())
        print(f"Spark SQL failed with exit code {result.returncode}; log: {log_path}", file=sys.stderr)
    return result, elapsed, log_path


def load_command(args):
    variables = {
        "RUN": args.run,
        "N": args.n,
        "REVIEWS_KEPT": args.reviews_kept,
        "TEXT_REVIEWS": args.reviews_with_tokens,
        "WORDS_TOTAL": args.tokens_total,
        "REPLACE": "replace" if args.replace else "no",
    }
    result, elapsed, log_path = run_sql("11_load_run.sql", variables,
                                         f"load_{args.run}", "10_create_tables.sql")
    print(f"ICEBERG_LOAD_DURATION_SECONDS={elapsed:.2f}")
    print(f"ICEBERG_LOAD_LOG={log_path}")
    return result.returncode


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    load = sub.add_parser("load")
    load.add_argument("--run", required=True, choices=("L0", "L1", "L2", "FULL"))
    load.add_argument("--n", required=True, type=int)
    load.add_argument("--reviews-kept", required=True, type=int)
    load.add_argument("--reviews-with-tokens", required=True, type=int)
    load.add_argument("--tokens-total", required=True, type=int)
    load.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    if args.command == "load":
        return load_command(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

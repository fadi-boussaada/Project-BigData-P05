#!/usr/bin/env python3
"""Run the reproducible Iceberg queries and compare L0 Q1/Q2 to Python references."""
import argparse
from pathlib import Path
import re
import sys

from iceberg_spark import ROOT, run_sql


def extract_rows(stdout):
    rows = {"Q1": [], "Q2": [], "Q3": [], "Q4S": [], "Q4H": []}
    for line in stdout.splitlines():
        line = line.strip()
        for marker in rows:
            if line.startswith(marker + "|"):
                rows[marker].append(line.split("|")[1:])
                break
    return rows


def read_tsv(path):
    return [line.rstrip("\r\n").split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line]


def write_tsv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    args = parser.parse_args()
    run = args.run
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run):
        parser.error("run must match [A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    if run == "L0":
        params = {"K": 3, "MIN_REVIEWS": 1, "PRODUCT_ID": "", "LOW_VOLUME_THRESHOLD": 5}
    else:
        params = {"K": 10, "MIN_REVIEWS": 20, "PRODUCT_ID": "", "LOW_VOLUME_THRESHOLD": 5}
    result, _, log_path = run_sql("30_queries.sql", {"RUN": run, **params}, f"queries_{run}")
    if result.returncode:
        print("RESULTAT: QUERIES NON VALIDES")
        return result.returncode

    rows = extract_rows(result.stdout)
    output_dir = ROOT / "data" / "gold_check"
    for marker, name in (("Q1", "q1"), ("Q2", "q2"), ("Q3", "q3"),
                         ("Q4S", "q4_snapshots"), ("Q4H", "q4_history")):
        write_tsv(output_dir / f"{name}_{run}.tsv", rows[marker])
        print(f"QUERY_ROWS|{name}_{run}={len(rows[marker])}")

    if not all(rows[key] for key in ("Q1", "Q2", "Q3", "Q4S", "Q4H")):
        print(f"Missing query output; full log: {log_path}")
        return 1

    if run == "L0":
        for name in ("q1", "q2"):
            expected = read_tsv(ROOT / "tests" / "expected" / f"{name}_L0.tsv")
            actual = rows["Q1" if name == "q1" else "Q2"]
            differences = sum(1 for left, right in zip(expected, actual) if left != right)
            differences += abs(len(expected) - len(actual))
            ok = expected == actual
            print(f"L0_QUERY_CHECK|{name}|expected={len(expected)}|obtained={len(actual)}|differences={differences}|{'OK' if ok else 'ECART'}")
            if not ok:
                return 1

    for marker in ("Q1", "Q2", "Q3", "Q4S", "Q4H"):
        for row in rows[marker][:5]:
            print(marker + "_FIRST|" + "|".join(row))
    print("RESULTAT: QUERIES VALIDES")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Independent streaming reference and output checks for MR3 monthly ratings."""
import argparse
import collections
import json
import math
import os
import re
import sys

MONTH_RE = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")
TOL = 5e-7


def parse_rating_line(line):
    fields = line.rstrip("\r\n").split("\t")
    if len(fields) != 4 or not fields[0] or not fields[1] or not MONTH_RE.fullmatch(fields[2]):
        return None
    try:
        number = float(fields[3])
    except ValueError:
        return None
    if not math.isfinite(number) or number < 1 or number > 5 or number != int(number):
        return None
    return fields[1], fields[2], int(number)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("silver_dir")
    ap.add_argument("mr3_output")
    ap.add_argument("--bad-records", type=int, default=0,
                    help="BAD_RECORDS Hadoop counter (expected 0)")
    ap.add_argument("--expected", help="optional exact expected TSV, used for L0")
    args = ap.parse_args()

    with open(os.path.join(args.silver_dir, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    expected_reviews = manifest["counts"]["reviews_kept"]

    reference = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    input_rows = bad_input = 0
    with open(os.path.join(args.silver_dir, "ratings.tsv"), encoding="utf-8") as f:
        for line in f:
            input_rows += 1
            parsed = parse_rating_line(line)
            if parsed is None:
                bad_input += 1
                continue
            product, month, rating = parsed
            row = reference[(product, month)]
            row[0] += 1
            row[1] += rating
            row[2 if rating <= 2 else 3 if rating == 3 else 4] += 1

    actual = {}
    malformed = duplicate = bad_month = class_mismatch = bad_count = bad_avg_range = bad_avg_math = 0
    max_avg_error = 0.0
    output_count = 0
    with open(args.mr3_output, encoding="utf-8") as f:
        for line in f:
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != 8:
                malformed += 1
                continue
            product, month = fields[:2]
            if not MONTH_RE.fullmatch(month):
                bad_month += 1
                continue
            try:
                count, total, low, neutral, high = map(int, fields[2:4] + fields[5:8])
                average = float(fields[4])
            except ValueError:
                malformed += 1
                continue
            output_count += 1
            key = (product, month)
            if key in actual:
                duplicate += 1
            actual[key] = (count, total, average, low, neutral, high)
            if low + neutral + high != count:
                class_mismatch += 1
            if count < 1:
                bad_count += 1
            if not 1.0 <= average <= 5.0:
                bad_avg_range += 1
            if count > 0:
                error = abs(total / count - average)
                max_avg_error = max(max_avg_error, error)
                if error > TOL:
                    bad_avg_math += 1

    failures = 0

    def report(label, passed, detail):
        nonlocal failures
        failures += not passed
        print(f"{label:<62} {detail} -> {'OK' if passed else 'ECART'}")

    report("BAD_RECORDS Hadoop == 0", args.bad_records == 0, f"({args.bad_records})")
    report("Lignes ratings valides == reviews_kept",
           bad_input == 0 and input_rows == expected_reviews,
           f"({input_rows} lignes, {bad_input} invalides / manifest={expected_reviews})")
    actual_reviews = sum(row[0] for row in actual.values())
    report("Somme count == reviews_kept",
           args.bad_records != 0 or actual_reviews == expected_reviews,
           f"({actual_reviews} / {expected_reviews})")
    report("Sortie sans ligne mal formee", malformed == 0, f"({malformed})")
    report("Cles (produit, mois) uniques", duplicate == 0, f"({duplicate} doublons)")
    report("Mois YYYY-MM valides", bad_month == 0, f"({bad_month} invalides)")
    report("low + neutral + high == count", class_mismatch == 0, f"({class_mismatch} ecarts)")
    report("count >= 1", bad_count == 0, f"({bad_count} violations)")
    report("1 <= avg <= 5", bad_avg_range == 0, f"({bad_avg_range} violations)")
    report(f"|sum/count - avg| <= {TOL}", bad_avg_math == 0,
           f"(ecart max {max_avg_error:.2e})")

    mismatches = []
    for key, expected in reference.items():
        got = actual.get(key)
        if (got is None or got[0] != expected[0] or got[1] != expected[1]
                or got[3:] != tuple(expected[2:])):
            mismatches.append(key)
        elif abs(got[2] - expected[1] / expected[0]) > TOL:
            mismatches.append(key)
    unexpected = set(actual) - set(reference)
    report("Comparaison complete avec recomputation Python",
           not mismatches and not unexpected,
           f"({len(reference)} cles attendues, {output_count} lignes, "
           f"{len(mismatches)} ecarts, {len(unexpected)} inattendues)")

    if args.expected:
        with open(args.expected, encoding="utf-8") as f:
            expected_lines = sorted(line.rstrip("\r\n") for line in f if line.strip())
        with open(args.mr3_output, encoding="utf-8") as f:
            actual_lines = sorted(line.rstrip("\r\n") for line in f if line.strip())
        report("Sortie identique au tableau attendu", actual_lines == expected_lines,
               f"({len(actual_lines)} / {len(expected_lines)} lignes)")

    print("RESULTAT :", "MR3 VALIDE" if failures == 0 else "MR3 NON VALIDE")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

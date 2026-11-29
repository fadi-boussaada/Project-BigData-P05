#!/usr/bin/env python3
"""Build independent L0 query references from the supplied MR2/MR3 expected TSVs."""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream, delimiter="\t"))


def six(value):
    return Decimal(value).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def main():
    manifest = ROOT / "data" / "silver" / "L0" / "manifest.json"
    n = subprocess.check_output(
        [sys.executable, str(ROOT / "scripts" / "manifest_get.py"), str(manifest),
         "counts.N_products_with_tokens"], text=True).strip()

    monthly = read_tsv(ROOT / "tests" / "expected" / "mr3_L0.tsv")
    product_reviews = {}
    product_month = {}
    global_month = {}
    for row in monthly:
        product, month = row[0], row[1]
        count, rating_sum = int(row[2]), int(row[3])
        product_reviews[product] = product_reviews.get(product, 0) + count
        product_month[(product, month)] = (count, row[4])
        total = global_month.setdefault(month, [0, 0])
        total[0] += count
        total[1] += rating_sum

    terms = {}
    for row in read_tsv(ROOT / "tests" / "expected" / "mr2_L0.tsv"):
        product, term, tf_raw, df, tfidf = row
        terms.setdefault(product, []).append((term, int(tf_raw), int(df), six(tfidf)))

    q1_rows = []
    for product in sorted(terms):
        if product_reviews.get(product, 0) < 1:
            continue
        ranked = sorted(terms[product], key=lambda item: (-item[3], item[0]))[:3]
        for rank, (term, tf_raw, df, tfidf) in enumerate(ranked, 1):
            q1_rows.append([product, str(rank), term, str(tf_raw), str(df), n,
                            f"{tfidf:.6f}", str(product_reviews[product])])

    q2_rows = []
    product_id = min(product_reviews, key=lambda product: (-product_reviews[product], product))
    for month in sorted(global_month):
        global_count, rating_sum = global_month[month]
        product_data = product_month.get((product_id, month))
        product_count = str(product_data[0]) if product_data else "NULL"
        product_avg = product_data[1] if product_data else "NULL"
        global_avg = six(Decimal(rating_sum) / Decimal(global_count))
        product_low = ("NULL" if product_data is None else
                       "true" if product_data[0] < 5 else "false")
        q2_rows.append([product_id, month, product_count, product_avg,
                        product_low, str(global_count), f"{global_avg:.6f}",
                        "true" if global_count < 5 else "false"])

    expected_dir = ROOT / "tests" / "expected"
    for filename, rows in (("q1_L0.tsv", q1_rows), ("q2_L0.tsv", q2_rows)):
        with (expected_dir / filename).open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write("\t".join(row) + "\n")
        print(f"{filename}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())

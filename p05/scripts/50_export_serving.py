#!/usr/bin/env python3
"""Export serving CSVs from the Iceberg tables without recomputing their statistics."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

from iceberg_spark import ROOT, run_sql


def marker_fields(stdout, marker):
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith(marker + "|"):
            return dict(part.split("=", 1) for part in line.split("|")[2:] if "=" in part)
    raise ValueError(f"Missing SQL marker: {marker}")


def manifest_value(manifest_path, key):
    return subprocess.check_output(
        [sys.executable, str(ROOT / "scripts" / "manifest_get.py"),
         str(manifest_path), key], text=True).strip()


def find_sampling_description(manifest):
    for container in (manifest, manifest.get("input", {}), manifest.get("params", {})):
        for key in ("sampling_description", "sample_description", "sampling"):
            value = container.get(key)
            if value not in (None, "", {}):
                return value
    return None


def merge_csv_parts(source_dir, destination):
    parts = sorted(path for path in source_dir.glob("part-*") if path.is_file())
    if not parts:
        raise FileNotFoundError(f"No Spark CSV part files in {source_dir}")
    rows_written = 0
    header = None
    with destination.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        for part in parts:
            with part.open("r", encoding="utf-8", newline="") as source:
                reader = csv.reader(source)
                part_header = next(reader, None)
                if part_header is None:
                    continue
                if header is None:
                    header = part_header
                    writer.writerow(header)
                elif part_header != header:
                    raise ValueError(f"CSV headers differ in {part}")
                for row in reader:
                    writer.writerow(row)
                    rows_written += 1
    if header is None:
        raise ValueError(f"Spark CSV has no header in {source_dir}")
    return rows_written


def count_csv_rows(path):
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        next(reader, None)
        return sum(1 for _ in reader)


def human_size(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("replace", nargs="?", choices=("replace",))
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.run):
        parser.error("run must match [A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    run = args.run
    replace = args.replace == "replace"
    target = ROOT / "serving" / run
    if target.exists() and not replace:
        print(f"EXPORT_REFUSED|run={run}|reason=output_exists|pass=replace")
        return 1

    temp_id = uuid.uuid4().hex
    export_root = ROOT / "data" / "gold_check" / "serving_tmp" / f"{run}_{temp_id}"
    export_root.mkdir(parents=True)
    docker_export_root = "/project/" + export_root.relative_to(ROOT).as_posix()
    stage = ROOT / "serving" / f".{run}.stage_{temp_id}"
    stage.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    try:
        result, _, log_path = run_sql(
            "50_export_serving.sql", {"RUN": run, "EXPORT_ROOT": docker_export_root},
            f"export_{run}_{temp_id}")
        if result.returncode:
            print(f"EXPORT_FAILED|run={run}|log={log_path}")
            return result.returncode

        expected = {key: int(value) for key, value in
                    marker_fields(result.stdout, "CHECK|export_counts").items()}
        files = {
            "products": "products.csv",
            "top_terms": "top_terms.csv",
            "monthly": "monthly.csv",
            "global_monthly": "global_monthly.csv",
        }
        for key, filename in files.items():
            merged = merge_csv_parts(export_root / key, stage / filename)
            actual = count_csv_rows(stage / filename)
            if merged != actual or actual != expected[key]:
                print(f"EXPORT_COUNT_MISMATCH|run={run}|file={filename}|sql={expected[key]}|merged={merged}|actual={actual}")
                return 1

        info_fields = marker_fields(result.stdout, "CHECK|run_info")
        date_fields = marker_fields(result.stdout, "CHECK|run_dates")
        manifest_path = ROOT / "data" / "silver" / run / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        run_info = {
            "run_id": run,
            "n_products": int(info_fields["n_products"]),
            "reviews_kept": int(info_fields["reviews_kept"]),
            "reviews_with_tokens": int(info_fields["reviews_with_tokens"]),
            "tokens_total": int(info_fields["tokens_total"]),
            "date_range": {"first_month": date_fields["first_month"],
                           "last_month": date_fields["last_month"]},
            "source_tables": [
                "p05.silver.review_ratings", "p05.silver.review_tokens",
                "p05.gold.product_terms", "p05.gold.product_month_metrics",
            ],
            "export_date": datetime.now(timezone.utc).date().isoformat(),
        }
        sampling = find_sampling_description(manifest)
        if sampling is not None:
            run_info["sampling_description"] = sampling
        with (stage / "run_info.json").open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(run_info, stream, ensure_ascii=False, indent=2)
            stream.write("\n")

        if target.exists():
            shutil.rmtree(target)
        os.replace(stage, target)
        for key, filename in files.items():
            path = target / filename
            print(f"EXPORT_FILE|run={run}|file={filename}|rows={expected[key]}|bytes={path.stat().st_size}|size={human_size(path.stat().st_size)}")
        info_path = target / "run_info.json"
        print(f"EXPORT_FILE|run={run}|file=run_info.json|bytes={info_path.stat().st_size}|size={human_size(info_path.stat().st_size)}")
        print(f"EXPORT_DURATION_SECONDS={time.perf_counter() - started:.2f}")
        print(f"EXPORT_RESULT|run={run}|VALID")
        return 0
    finally:
        shutil.rmtree(export_root, ignore_errors=True)
        shutil.rmtree(stage, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

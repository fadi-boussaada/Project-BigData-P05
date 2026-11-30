#!/usr/bin/env python3
"""Run the P05 stages in dependency order and preserve a machine-readable summary."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
DCF = ROOT / "docker" / "docker-compose.yml"
RUN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
BAD_COUNTER_RE = re.compile(r"\b(BAD_LINES|BAD_RECORDS)\s*=\s*(\d+)\b")


class Pipeline:
    def __init__(self, run, replace, sequential, test_fail_mr1=False, test_mr1_input=None):
        self.run, self.replace, self.sequential = run, replace, sequential
        self.test_fail_mr1 = test_fail_mr1
        self.test_mr1_input = test_mr1_input
        self.started = datetime.now(timezone.utc)
        self.log_dir = ROOT / "logs" / run
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / (self.started.strftime("%Y%m%dT%H%M%SZ") + ".log")
        self.steps = []
        self.log = []

    def command(self, name, args, required=True, timeout=None, expected_code=0):
        start = time.perf_counter()
        proc = subprocess.run(args, cwd=ROOT, text=True, capture_output=True,
                              timeout=timeout, shell=False)
        elapsed = round(time.perf_counter() - start, 3)
        bad_counters = {name: int(value) for name, value in
                        BAD_COUNTER_RE.findall(proc.stdout + "\n" + proc.stderr)}
        bad_counters = {name: value for name, value in bad_counters.items() if value > 0}
        passed = proc.returncode == expected_code and not bad_counters
        result = {"step": name, "command": [str(x) for x in args],
                  "duration_seconds": elapsed, "exit_code": proc.returncode,
                  "passed": passed, "bad_counters": bad_counters}
        self.steps.append(result)
        self.log.extend([f"$ {' '.join(map(str, args))}", proc.stdout, proc.stderr,
                         f"STEP|{name}|seconds={elapsed:.3f}|exit={proc.returncode}"])
        if required and not passed:
            if bad_counters:
                raise RuntimeError(f"{name} is INVALID: BAD counter(s) {bad_counters}")
            raise RuntimeError(f"{name} failed with exit code {proc.returncode}")
        return proc

    def hdfs(self, *args):
        return ["docker", "compose", "-f", str(DCF), "exec", "-T", "namenode", "hdfs", "dfs", *args]

    def preflight(self):
        if not RUN_RE.fullmatch(self.run):
            raise RuntimeError("RUN must match [A-Za-z0-9][A-Za-z0-9_-]{0,63}")
        manifest = ROOT / "data" / "silver" / self.run / "manifest.json"
        ratings = ROOT / "data" / "silver" / self.run / "ratings.tsv"
        tokens = ROOT / "data" / "silver" / self.run / "tokens.tsv"
        if not all(p.is_file() for p in (manifest, ratings, tokens)):
            raise RuntimeError(f"Silver inputs or manifest missing for {self.run}")
        info = json.loads(manifest.read_text(encoding="utf-8"))
        counts = info["counts"]
        actual = {"reviews_kept": sum(1 for _ in ratings.open(encoding="utf-8")),
                  "reviews_with_tokens": sum(1 for _ in tokens.open(encoding="utf-8"))}
        for key, value in actual.items():
            if int(counts[key]) != value:
                raise RuntimeError(f"Manifest mismatch {key}: {counts[key]} != {value}")
        self.command("docker", ["docker", "info", "--format", "{{.ServerVersion}}"])
        remote = f"/p05/silver/{self.run}"
        self.command("HDFS silver", self.hdfs("-test", "-e", f"{remote}/ratings/ratings.tsv"))
        for label, key, remote_file in (
            ("HDFS ratings", "reviews_kept", f"{remote}/ratings/ratings.tsv"),
            ("HDFS tokens", "reviews_with_tokens", f"{remote}/tokens/tokens.tsv")):
            result = self.command(label + " line count", ["docker", "compose", "-f", str(DCF), "exec", "-T", "namenode", "bash", "-o", "pipefail", "-c", f"hdfs dfs -cat {remote_file} | wc -l"])
            try:
                hdfs_count = int(result.stdout.strip())
            except ValueError as exc:
                raise RuntimeError(f"Could not parse {label} line count: {result.stdout!r}") from exc
            if hdfs_count != int(counts[key]):
                raise RuntimeError(f"Manifest/HDFS mismatch for {key}: {counts[key]} != {hdfs_count}")
        local_outputs = [ROOT / "data" / "gold_check" / f"mr1_{self.run}.tsv",
                         ROOT / "data" / "gold_check" / f"mr2_{self.run}.tsv",
                         ROOT / "data" / "gold_check" / f"mr3_{self.run}.tsv"]
        if not self.replace:
            for path in local_outputs + [ROOT / "serving" / self.run]:
                if path.exists():
                    raise RuntimeError(f"Local output already exists: {path}; use --replace")
        else:
            for path in local_outputs:
                if path.exists():
                    path.unlink()
        if self.replace:
            for path in (f"/p05/gold/mr1_product_tf/{self.run}",
                         f"/p05/gold/mr2_tfidf/{self.run}",
                         f"/p05/gold/mr3_product_month/{self.run}"):
                self.command("remove requested output " + path, self.hdfs("-rm", "-r", "-f", path), required=False)
        else:
            for path in (f"/p05/gold/mr1_product_tf/{self.run}",
                         f"/p05/gold/mr2_tfidf/{self.run}",
                         f"/p05/gold/mr3_product_month/{self.run}"):
                probe = self.command("output absence " + path, self.hdfs("-test", "-e", path),
                                     required=False, expected_code=1)
                if probe.returncode == 0:
                    raise RuntimeError(f"Output already exists: {path}; use --replace")
                if probe.returncode != 1:
                    raise RuntimeError(f"Could not verify output path absence: {path}")
        self.counts = counts

    def run_job(self, label, bat):
        if label == "MR1" and self.test_fail_mr1:
            missing = f"/p05/silver/{self.run}/tokens/__missing_test_input__"
            output = f"/p05/gold/mr1_product_tf/{self.run}"
            return self.command(label, ["docker", "compose", "-f", str(DCF), "exec", "-T",
                                        "namenode", "hadoop", "jar",
                                        "/project/mr/mr1-tf/target/p05-mr1-0.1.jar",
                                        "tn.isima.p05.mr1.Mr1Driver", missing, output])
        if label == "MR1" and self.test_mr1_input:
            output = f"/p05/gold/mr1_product_tf/{self.run}"
            return self.command(label, ["docker", "compose", "-f", str(DCF), "exec", "-T",
                                        "namenode", "hadoop", "jar",
                                        "/project/mr/mr1-tf/target/p05-mr1-0.1.jar",
                                        "tn.isima.p05.mr1.Mr1Driver", self.test_mr1_input, output])
        return self.command(label, ["cmd.exe", "/d", "/c", str(ROOT / "scripts" / bat), self.run])

    def execute(self):
        self.preflight()
        for bat, jar in (("10_build_mr1.bat", ROOT / "mr/mr1-tf/target/p05-mr1-0.1.jar"),
                         ("20_build_mr2.bat", ROOT / "mr/mr2-tfidf/target/p05-mr2-0.1.jar"),
                         ("30_build_mr3.bat", ROOT / "mr/mr3-trends/target/p05-mr3-0.1.jar")):
            if not jar.is_file():
                self.command("build " + jar.name, ["cmd.exe", "/d", "/c", str(ROOT / "scripts" / bat)])
        jobs = [("MR1", "11_run_mr1.bat"), ("MR3", "31_run_mr3.bat")]
        if self.sequential:
            states = {name: self._safe_job(name, bat) for name, bat in jobs}
        else:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = {name: pool.submit(self._safe_job, name, bat) for name, bat in jobs}
                states = {name: future.result() for name, future in futures.items()}
        if states["MR1"]:
            self.run_job("MR2", "21_run_mr2.bat")
        else:
            self.log.append("DEPENDENCY|MR2|NOT_STARTED|MR1_FAILED")
        checks = [
            ("MR1 check", ["scripts/12_check_mr1.py", f"data/silver/{self.run}", f"data/gold_check/mr1_{self.run}.tsv"], states["MR1"]),
            ("MR2 check", ["scripts/22_check_mr2.py", f"data/silver/{self.run}", f"data/gold_check/mr1_{self.run}.tsv", f"data/gold_check/mr2_{self.run}.tsv"] + (["--light"] if self.run == "FULL" else []), states["MR1"]),
            ("MR3 check", ["scripts/32_check_mr3.py", f"data/silver/{self.run}", f"data/gold_check/mr3_{self.run}.tsv"], states["MR3"]),
        ]
        for name, checkargs, job_succeeded in checks:
            if name.startswith("MR2") and not states["MR1"]:
                continue
            self.command(name, [sys.executable, *checkargs], required=job_succeeded)
        if not states["MR1"]:
            raise RuntimeError("MR1 failed; MR2 was not started. MR3 was allowed to finish and was checked.")
        if not states["MR3"]:
            raise RuntimeError("MR3 failed; subsequent checks were run where possible and Iceberg load was stopped.")
        self.command("Iceberg load", ["cmd.exe", "/d", "/c", str(ROOT / "scripts/40_load_iceberg.bat"), self.run] + (["replace"] if self.replace else []))
        self.command("Iceberg check", [sys.executable, "scripts/41_check_iceberg.py", self.run])
        self.command("queries", ["cmd.exe", "/d", "/c", str(ROOT / "scripts/42_run_queries.bat"), self.run])
        self.command("serving export", ["cmd.exe", "/d", "/c", str(ROOT / "scripts/50_export_serving.bat"), self.run] + (["replace"] if self.replace else []))

    def _safe_job(self, name, bat):
        try:
            self.run_job(name, bat)
            return True
        except Exception as exc:
            self.log.append(f"STEP_ERROR|{name}|{exc}")
            return False

    def write_report(self, error=None):
        summary = {"run": self.run, "started_utc": self.started.isoformat(),
                   "finished_utc": datetime.now(timezone.utc).isoformat(),
                   "parameters": {"replace": self.replace, "sequential": self.sequential,
                                  "test_fail_mr1": self.test_fail_mr1,
                                  "test_mr1_input": self.test_mr1_input},
                   "steps": self.steps, "success": error is None, "error": str(error) if error else None,
                   "versions": {"python": sys.version.split()[0], "platform": sys.platform,
                                "hadoop_image": "apache/hadoop:3.3.6",
                                "spark_image": "apache/spark:3.5.3",
                                "iceberg_runtime": "1.6.1",
                                "mr1_jar": "mr/mr1-tf/target/p05-mr1-0.1.jar",
                                "mr2_jar": "mr/mr2-tfidf/target/p05-mr2-0.1.jar",
                                "mr3_jar": "mr/mr3-trends/target/p05-mr3-0.1.jar"}}
        path = self.log_dir / "run_summary.json"
        path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.log.append("SUMMARY|" + json.dumps(summary, ensure_ascii=False))
        self.log_path.write_text("\n".join(self.log) + "\n", encoding="utf-8")
        print(f"PIPELINE_LOG|{self.log_path}")
        print(f"PIPELINE_SUMMARY|{path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--sequential", action="store_true", help="compatibilité : exécution séquentielle (déjà le défaut)")
    parser.add_argument("--parallel", action="store_true", help="exécuter MR1 et MR3 en parallèle")
    parser.add_argument("--test-fail-mr1", action="store_true",
                        help=argparse.SUPPRESS)
    parser.add_argument("--test-mr1-input", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.sequential and args.parallel:
        parser.error("--sequential and --parallel are mutually exclusive")
    pipeline = Pipeline(args.run, args.replace, not args.parallel, args.test_fail_mr1,
                        args.test_mr1_input)
    error = None
    try:
        pipeline.execute()
    except Exception as exc:
        error = exc
        print(f"PIPELINE_ERROR|{exc}", file=sys.stderr)
    finally:
        pipeline.write_report(error)
    print("RESULTAT: PIPELINE VALIDE" if error is None else "RESULTAT: PIPELINE NON VALIDE")
    return 0 if error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""P05 - Semaine 3 : verifie une sortie MR1 contre une reference calculee independamment.

Controles :
  1. somme de tous les tf_raw == tokens_total du manifest du run silver   (toujours)
  2. comparaison paire par paire (parent_asin, terme) avec un recalcul Python depuis tokens.tsv
     (desactivee avec --totals-only : sur FULL le dictionnaire Python serait trop gros pour la memoire)
  3. aucune ligne mal formee, aucun tf <= 0

Usage (depuis p05) :
  python scripts/12_check_mr1.py data/silver/L0 data/gold_check/mr1_L0.tsv
  python scripts/12_check_mr1.py data/silver/FULL data/gold_check/mr1_FULL.tsv --totals-only
"""
import argparse, collections, json, os, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("silver_dir", help="dossier du run silver (tokens.tsv + manifest.json)")
    ap.add_argument("mr1_output", help="sortie MR1 exportee (parent_asin TAB terme TAB tf)")
    ap.add_argument("--totals-only", action="store_true")
    a = ap.parse_args()

    with open(os.path.join(a.silver_dir, "manifest.json"), encoding="utf-8") as f:
        expected_total = json.load(f)["counts"]["tokens_total"]

    got_total, bad, nonpos, n_pairs = 0, 0, 0, 0
    got = {}
    with open(a.mr1_output, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) != 3 or not p[2].isdigit():
                bad += 1
                continue
            tf = int(p[2])
            if tf <= 0:
                nonpos += 1
            got_total += tf
            n_pairs += 1
            if not a.totals_only:
                got[(p[0], p[1])] = tf

    ok = True
    print(f"Paires (produit, terme) en sortie : {n_pairs}")
    print(f"Somme des tf   : {got_total}  | tokens_total du manifest : {expected_total}  ->",
          "OK" if got_total == expected_total else "ECART")
    ok &= got_total == expected_total
    print(f"Lignes mal formees : {bad} | tf <= 0 : {nonpos}  ->", "OK" if bad == 0 and nonpos == 0 else "ECART")
    ok &= bad == 0 and nonpos == 0

    if not a.totals_only:
        ref = collections.Counter()
        with open(os.path.join(a.silver_dir, "tokens.tsv"), encoding="utf-8") as f:
            for line in f:
                _, pa, toks = line.rstrip("\n").split("\t")
                for w in toks.split():
                    ref[(pa, w)] += 1
        diff = [k for k in set(ref) | set(got) if ref.get(k, 0) != got.get(k, 0)]
        print(f"Comparaison avec la reference Python : {len(ref)} paires attendues, {len(diff)} differences  ->",
              "OK" if not diff else "ECART")
        for k in sorted(diff)[:10]:
            print("   ", k, "attendu", ref.get(k, 0), "obtenu", got.get(k, 0))
        ok &= not diff

    print("RESULTAT :", "MR1 VALIDE" if ok else "MR1 NON VALIDE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

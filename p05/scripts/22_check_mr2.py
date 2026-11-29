#!/usr/bin/env python3
"""P05 - Semaine 3 : verifie une sortie MR2 (TF-IDF) contre la sortie MR1 et la formule du projet.

Controles (lecture en flux ; memoire ~ taille du vocabulaire, pas du nombre de couples) :
  1. nombre de lignes MR2 == nombre de lignes MR1
  2. nombre de produits distincts en sortie == N (manifest du silver)
  3. pour chaque terme : df ecrit == nombre de produits de ce terme dans MR1 (calcul independant)
  4. tfidf recalcule avec (1+ln tf) * ln((N+1)/(df+1)), ecart max <= 1e-6 ; tfidf >= 0 ; = 0 si df == N
  5. sauf --light : l'ensemble des (produit, terme, tf) de MR2 == celui de MR1 (couple par couple)

Usage (depuis p05) :
  python scripts/22_check_mr2.py data/silver/L1 data/gold_check/mr1_L1.tsv data/gold_check/mr2_L1.tsv
  python scripts/22_check_mr2.py data/silver/FULL data/gold_check/mr1_FULL.tsv data/gold_check/mr2_FULL.tsv --light
"""
import argparse, collections, json, math, os, sys

TOL = 1e-6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("silver_dir")
    ap.add_argument("mr1_output")
    ap.add_argument("mr2_output")
    ap.add_argument("--light", action="store_true", help="pas de comparaison couple par couple (gros volumes)")
    a = ap.parse_args()

    with open(os.path.join(a.silver_dir, "manifest.json"), encoding="utf-8") as f:
        N = json.load(f)["counts"]["N_products_with_tokens"]

    # --- MR1 : df de reference (independant de MR2) et, si demande, tous les couples
    df_ref = collections.Counter()
    n1 = 0
    mr1_pairs = {} if not a.light else None
    with open(a.mr1_output, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            df_ref[p[1]] += 1
            n1 += 1
            if mr1_pairs is not None:
                mr1_pairs[(p[0], p[1])] = int(p[2])

    # --- MR2
    n2, bad, neg, zero_wrong, max_err = 0, 0, 0, 0, 0.0
    products = set()
    df_count = collections.Counter()
    df_written = {}
    df_incoherent = 0
    bad_df_eq_n = 0
    mr2_pairs = {} if not a.light else None
    with open(a.mr2_output, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) != 5:
                bad += 1
                continue
            try:
                tf, df, w = int(p[2]), int(p[3]), float(p[4])
            except ValueError:
                bad += 1
                continue
            n2 += 1
            products.add(p[0])
            df_count[p[1]] += 1
            if df_written.setdefault(p[1], df) != df:
                df_incoherent += 1
            exp = (1 + math.log(tf)) * math.log((N + 1) / (df + 1))
            max_err = max(max_err, abs(exp - w))
            if w < 0:
                neg += 1
            if df == N and w != 0.0:
                bad_df_eq_n += 1
            if mr2_pairs is not None:
                mr2_pairs[(p[0], p[1])] = tf

    ok = True

    def report(label, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        print(f"{label:<62} {detail} -> {'OK' if cond else 'ECART'}")

    report("Lignes MR2 == lignes MR1", n2 == n1, f"({n2} / {n1})")
    report("Lignes mal formees", bad == 0, f"({bad})")
    report(f"Produits distincts == N", len(products) == N, f"({len(products)} / N={N})")
    df_mismatch = [t for t in df_ref if df_written.get(t) != df_ref[t] or df_count.get(t) != df_ref[t]]
    report("df ecrit == df recalcule depuis MR1, pour chaque terme", not df_mismatch,
           f"({len(df_ref)} termes, {len(df_mismatch)} ecarts)")
    report("df identique sur toutes les lignes d'un meme terme", df_incoherent == 0, f"({df_incoherent})")
    report(f"tfidf recalcule (ecart max <= {TOL})", max_err <= TOL, f"(ecart max {max_err:.2e})")
    report("tfidf >= 0", neg == 0, f"({neg} negatifs)")
    report("tfidf == 0 quand df == N", bad_df_eq_n == 0, f"({bad_df_eq_n} violations)")
    if not a.light:
        report("Couples (produit, terme, tf) identiques a MR1", mr2_pairs == mr1_pairs,
               f"({len(mr1_pairs)} attendus, {len(mr2_pairs)} obtenus)")

    print("RESULTAT :", "MR2 VALIDE" if ok else "MR2 NON VALIDE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

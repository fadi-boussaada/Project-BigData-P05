#!/usr/bin/env python3
"""P05 - Semaine 2 : preparateur streaming (bronze -> silver).

Lit un fichier JSONL(.gz) d'avis Amazon ligne par ligne (memoire bornee) et produit :
  tokens.tsv   : review_key <TAB> parent_asin <TAB> tokens separes par des espaces   (pour MR1/MR2)
  ratings.tsv  : review_key <TAB> parent_asin <TAB> YYYY-MM <TAB> rating             (pour MR3)
  rejects.jsonl: echantillon des lignes rejetees (user_id masque), par motif
  manifest.json: parametres, empreintes, compteurs (traçabilite NF07)

Regles (config/prep_params.json et config/stopwords_en.txt, versionnees) :
  - validation : JSON valide, parent_asin present, rating dans [1,5], timestamp en ms decodable,
                 titre ou texte non vide ; chaque rejet est compte par motif.
  - dedoublonnage : cle = blake2b-128(user_id|parent_asin|asin|timestamp|text) ; on garde la 1re occurrence.
                    Controle de collision par une 2e empreinte independante.
  - NLP : NFKC, minuscules, "n't" -> "not" (cas speciaux can't/won't/...), tokens [a-z]+ (chiffres exclus),
          stop words anglais (sauf no/not), mots < 3 lettres exclus (sauf no/not).
  - un avis sans aucun token apres nettoyage reste dans ratings.tsv (MR3) mais pas dans tokens.tsv.

Aucun ecrasement : le dossier de sortie data/silver/<run_id>/ ne doit pas exister.

Usage :
  python scripts/05_prepare_silver.py data/toy/toy_reviews.jsonl.gz --out-root data/silver
"""
import argparse, collections, datetime as dt, gzip, hashlib, json, os, re, sys, unicodedata

SCRIPT_VERSION = "0.1"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def opener(path):
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, "rt", encoding="utf-8", errors="replace")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_params(params_path, stop_path):
    with open(params_path, encoding="utf-8") as f:
        params = json.load(f)
    with open(stop_path, encoding="utf-8") as f:
        stop = {w.strip() for w in f if w.strip()}
    return params, stop


def tokenize(text, params, stop):
    """Applique les regles NLP v0 et retourne la liste de tokens."""
    t = unicodedata.normalize("NFKC", text).lower().replace("’", "'").replace("`", "'")
    for k, v in params["negation_special_cases"].items():
        t = re.sub(r"\b" + re.escape(k) + r"\b", v, t)
    t = re.sub(r"n't\b", " not", t)
    keep = set(params["keep_words"])
    minlen = params["min_token_len"]
    return [w for w in re.findall(params["token_regex"], t) if w in keep or (len(w) >= minlen and w not in stop)]


def review_keys(user_id, pa, asin, ts, text):
    """Retourne (cle 128 bits, empreinte de controle 64 bits) pour le dedoublonnage."""
    raw = "\x1f".join([str(user_id), pa, str(asin), str(ts), text]).encode("utf-8", "replace")
    key = hashlib.blake2b(raw, digest_size=16).digest()
    chk = hashlib.blake2b(raw, digest_size=8, salt=b"p05chk").digest()
    return key, chk


def mask_line(line):
    return re.sub(r'("user_id"\s*:\s*")[^"]*', r"\1<masque>", line)[:200]


def validate(r, params):
    """Retourne (motif_de_rejet | None, timestamp, rating)."""
    if not isinstance(r, dict):
        return "json_invalide", None, None
    pa = r.get("parent_asin")
    if not pa or not isinstance(pa, str):
        return "parent_asin_absent", None, None
    rt = r.get("rating")
    if (not isinstance(rt, (int, float)) or isinstance(rt, bool)
            or not (params["rating_min"] <= rt <= params["rating_max"])):
        return "rating_hors_[1,5]_ou_absent", None, None
    ts = r.get("timestamp")
    if not isinstance(ts, (int, float)) or isinstance(ts, bool) or ts <= 0:
        return "timestamp_absent_ou_invalide", None, None
    if not (params["min_valid_timestamp"] <= ts <= params["max_valid_timestamp"]):
        return "timestamp_unite_ou_plage_invalide", None, None
    txt = r.get("text") if isinstance(r.get("text"), str) else ""
    ttl = r.get("title") if isinstance(r.get("title"), str) else ""
    if not txt.strip() and not ttl.strip():
        return "texte_et_titre_vides", None, None
    return None, ts, float(rt)


def run(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--out-root", default=os.path.join(ROOT, "data", "silver"))
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--params", default=os.path.join(ROOT, "config", "prep_params.json"))
    ap.add_argument("--stopwords", default=os.path.join(ROOT, "config", "stopwords_en.txt"))
    ap.add_argument("--max-lines", type=int, default=0, help="debug uniquement (biais d'ordre)")
    ap.add_argument("--reject-samples", type=int, default=20, help="lignes rejetees conservees par motif")
    a = ap.parse_args(argv)

    params, stop = load_params(a.params, a.stopwords)
    now = dt.datetime.now(dt.timezone.utc)
    base = os.path.basename(a.input).replace(".jsonl.gz", "").replace(".jsonl", "")
    run_id = a.run_id or f"{now.strftime('%Y%m%dT%H%M%SZ')}_{base}"
    out_dir = os.path.join(a.out_root, run_id)
    if os.path.exists(out_dir):
        sys.exit(f"Refus : {out_dir} existe deja (pas d'ecrasement silencieux).")
    os.makedirs(out_dir)

    paths = {n: os.path.join(out_dir, n) for n in ("tokens.tsv", "ratings.tsv", "rejects.jsonl")}
    rejects = collections.Counter()
    samples = collections.Counter()
    seen = {}
    prod_ratings, prod_tokens = set(), set()
    c = collections.Counter()

    with opener(a.input) as fin, \
            open(paths["tokens.tsv"], "w", encoding="utf-8", newline="\n") as ftok, \
            open(paths["ratings.tsv"], "w", encoding="utf-8", newline="\n") as frat, \
            open(paths["rejects.jsonl"], "w", encoding="utf-8", newline="\n") as frej:

        def reject(reason, lineno, line):
            rejects[reason] += 1
            if samples[reason] < a.reject_samples:
                samples[reason] += 1
                frej.write(json.dumps({"line": lineno, "reason": reason, "start": mask_line(line)},
                                      ensure_ascii=False) + "\n")

        for lineno, line in enumerate(fin, 1):
            if a.max_lines and lineno > a.max_lines:
                break
            c["lines_read"] += 1
            line = line.strip()
            if not line:
                reject("ligne_vide", lineno, line)
                continue
            try:
                r = json.loads(line)
            except Exception:
                reject("json_invalide", lineno, line)
                continue
            why, ts, rating = validate(r, params)
            if why:
                reject(why, lineno, line)
                continue

            pa = r["parent_asin"]
            txt = r.get("text") if isinstance(r.get("text"), str) else ""
            ttl = r.get("title") if isinstance(r.get("title"), str) else ""

            key, chk = review_keys(r.get("user_id"), pa, r.get("asin"), ts, txt)
            prev = seen.get(key)
            if prev is None:
                seen[key] = chk
            elif prev == chk:
                c["duplicates_removed"] += 1
                continue
            else:                      # meme cle, contenu different : collision (conservee, comptee)
                c["key_collisions"] += 1
            rkey = key.hex()

            month = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).strftime("%Y-%m")
            frat.write(f"{rkey}\t{pa}\t{month}\t{rating}\n")
            prod_ratings.add(pa)
            c["ratings_rows"] += 1

            toks = []
            for fld in params["text_fields"]:
                v = r.get(fld)
                if isinstance(v, str) and v:
                    toks += tokenize(v, params, stop)
            if toks:
                ftok.write(f"{rkey}\t{pa}\t{' '.join(toks)}\n")
                prod_tokens.add(pa)
                c["tokens_rows"] += 1
                c["tokens_total"] += len(toks)
            else:
                c["reviews_without_tokens"] += 1

    manifest = {
        "run_id": run_id,
        "script": "05_prepare_silver.py", "script_version": SCRIPT_VERSION,
        "created_utc": now.isoformat(timespec="seconds"),
        "input": {"path": a.input, "sha256": sha256_file(a.input), "max_lines": a.max_lines or None},
        "params_file": a.params, "params_sha256": sha256_file(a.params), "params": params,
        "stopwords_file": a.stopwords, "stopwords_sha256": sha256_file(a.stopwords),
        "stopwords_count": len(stop),
        "counts": {
            "lines_read": c["lines_read"],
            "rejected_total": sum(rejects.values()),
            "rejected_by_reason": dict(rejects),
            "valid_before_dedup": c["lines_read"] - sum(rejects.values()),
            "duplicates_removed": c["duplicates_removed"],
            "key_collisions": c["key_collisions"],
            "reviews_kept": c["ratings_rows"],
            "reviews_with_tokens": c["tokens_rows"],
            "reviews_without_tokens": c["reviews_without_tokens"],
            "tokens_total": c["tokens_total"],
            "products_in_ratings": len(prod_ratings),
            "N_products_with_tokens": len(prod_tokens),
        },
        "outputs": {n: {"path": p, "bytes": os.path.getsize(p), "sha256": sha256_file(p)} for n, p in paths.items()},
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return manifest, out_dir


def main():
    m, out_dir = run()
    k = m["counts"]
    print(f"Run             : {m['run_id']}")
    print(f"Lignes lues     : {k['lines_read']}")
    print(f"Rejets          : {k['rejected_total']} {k['rejected_by_reason'] or ''}")
    print(f"Doublons retires: {k['duplicates_removed']} | collisions de cle : {k['key_collisions']}")
    print(f"Avis conserves  : {k['reviews_kept']} (ratings) | {k['reviews_with_tokens']} (tokens) | sans token : {k['reviews_without_tokens']}")
    print(f"Tokens (total)  : {k['tokens_total']} | N produits avec tokens : {k['N_products_with_tokens']}")
    print(f"Sortie          : {out_dir}")


if __name__ == "__main__":
    main()

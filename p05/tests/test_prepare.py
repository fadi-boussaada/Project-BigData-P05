"""Tests du preparateur (T01, T02). Lancer :  python -m unittest tests.test_prepare -v   (depuis p05/)
ou : python tests/test_prepare.py
"""
import importlib.util, json, os, shutil, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("prep", os.path.join(ROOT, "scripts", "05_prepare_silver.py"))
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)

PARAMS, STOP = prep.load_params(os.path.join(ROOT, "config", "prep_params.json"),
                                os.path.join(ROOT, "config", "stopwords_en.txt"))
TOY = os.path.join(ROOT, "data", "toy", "toy_reviews.jsonl")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def tok(s):
    return prep.tokenize(s, PARAMS, STOP)


class TestTokens(unittest.TestCase):          # T02
    def test_negation_dont(self):
        self.assertEqual(tok("I don't like it"), ["not", "like"])

    def test_negation_special_cases(self):
        self.assertEqual(tok("can't complain"), ["not", "complain"])
        self.assertEqual(tok("It won't leak"), ["not", "leak"])
        self.assertEqual(tok("I cannot recommend"), ["not", "recommend"])

    def test_curly_apostrophe(self):
        self.assertEqual(tok("It isn’t good"), ["not", "good"])

    def test_no_and_not_kept(self):
        self.assertEqual(tok("No problem. Not noisy!"), ["no", "problem", "not", "noisy"])

    def test_numbers_and_short_words_removed(self):
        self.assertEqual(tok("14 gauge, AC unit"), ["gauge", "unit"])

    def test_punctuation_and_case(self):
        self.assertEqual(tok("Very QUIET, reliable... delivery was fast!"), ["quiet", "reliable", "delivery", "fast"])


class TestRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, path, run_id="t"):
        return prep.run([path, "--out-root", self.tmp, "--run-id", run_id])

    def test_toy_counts(self):                 # T01
        m, out = self._run(TOY)
        k = m["counts"]
        self.assertEqual(k["lines_read"], 15)
        self.assertEqual(k["rejected_by_reason"], {"json_invalide": 1, "parent_asin_absent": 1,
                                                    "rating_hors_[1,5]_ou_absent": 1})
        self.assertEqual(k["reviews_kept"], 12)
        self.assertEqual(k["duplicates_removed"], 0)
        self.assertEqual(k["N_products_with_tokens"], 3)

    def test_toy_content(self):
        m, out = self._run(TOY)
        lines = read(os.path.join(out, "tokens.tsv")).splitlines()
        by_text = {l.split("\t")[2] for l in lines}
        self.assertIn("good quiet clean not noisy", by_text)
        months = {l.split("\t")[2] for l in read(os.path.join(out, "ratings.tsv")).splitlines()}
        self.assertEqual(months, {"2023-01", "2023-02", "2023-03", "2023-04"})

    def test_no_overwrite(self):
        self._run(TOY, "same")
        with self.assertRaises(SystemExit):
            self._run(TOY, "same")

    def test_duplicates_removed(self):
        good = read(TOY).splitlines()[:3]
        p = os.path.join(self.tmp, "dup.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(good + [good[0]]) + "\n")
        m, _ = self._run(p, "d")
        self.assertEqual(m["counts"]["duplicates_removed"], 1)
        self.assertEqual(m["counts"]["reviews_kept"], 3)

    def test_review_without_tokens_stays_in_ratings(self):
        p = os.path.join(self.tmp, "short.jsonl")
        row = {"rating": 3.0, "title": "ok", "text": "ok", "asin": "A", "parent_asin": "P",
               "user_id": "U", "timestamp": 1672574400000}
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        m, _ = self._run(p, "s")
        self.assertEqual(m["counts"]["reviews_kept"], 1)
        self.assertEqual(m["counts"]["reviews_without_tokens"], 1)
        self.assertEqual(m["counts"]["reviews_with_tokens"], 0)

    def test_early_timestamp_accepted(self):   # leçon de l'audit : oct. 2000 en ms est valide
        p = os.path.join(self.tmp, "early.jsonl")
        row = {"rating": 4.0, "title": "t", "text": "good cord", "asin": "A", "parent_asin": "P",
               "user_id": "U", "timestamp": 972311843000}
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        m, out = self._run(p, "e")
        self.assertEqual(m["counts"]["rejected_total"], 0)
        self.assertIn("2000-10", read(os.path.join(out, "ratings.tsv")))


if __name__ == "__main__":
    unittest.main(verbosity=2)

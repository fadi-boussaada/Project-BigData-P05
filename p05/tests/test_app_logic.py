import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from app import logic


ROOT = Path(__file__).resolve().parents[1]


class AppLogicTests(unittest.TestCase):
    def test_low_volume_flag_boundaries_and_missing_value(self):
        self.assertTrue(logic.low_volume_flag(4, 5))
        self.assertFalse(logic.low_volume_flag(5, 5))
        self.assertIsNone(logic.low_volume_flag(None, 5))

    def test_threshold_filters_products_for_display(self):
        products = pd.DataFrame({"parent_asin": ["A", "B"], "review_count": [4, 20]})
        self.assertEqual(logic.filter_products(products, 20)["parent_asin"].tolist(), ["B"])

    def test_absent_month_is_a_gap_not_zero(self):
        monthly = pd.DataFrame({
            "parent_asin": ["A", "A"], "month": ["2023-01", "2023-03"],
            "review_count": [2, 1], "rating_avg": [4.0, 5.0],
        })
        global_monthly = pd.DataFrame({
            "month": ["2023-01", "2023-02", "2023-03"],
            "review_count": [2, 1, 1], "rating_avg": [4.0, 3.0, 5.0],
        })
        series = logic.complete_month_series(monthly, global_monthly, "A")
        missing = series.loc[series["month"] == "2023-02"].iloc[0]
        self.assertTrue(pd.isna(missing["review_count"]))
        self.assertTrue(pd.isna(missing["rating_avg"]))

    def test_top_k_orders_ties_by_term(self):
        terms = pd.DataFrame({
            "parent_asin": ["A"] * 3, "term": ["zeta", "alpha", "middle"],
            "tfidf": [1.0, 1.0, 0.5], "tf_raw": [1, 1, 1], "df": [1, 1, 1],
        })
        self.assertEqual(logic.top_k_terms(terms, "A", 2)["term"].tolist(), ["alpha", "zeta"])

    def test_class_shares_sum_to_one(self):
        result = logic.class_distribution(2, 1, 7)
        self.assertAlmostEqual(float(result["Part"].sum()), 1.0)

    def test_six_decimal_format(self):
        self.assertEqual(logic.format_six(2.5), "2.500000")

    def test_negative_control_detects_altered_expected_count(self):
        actual = {"products": 3}
        deliberately_wrong_expected = {"products": 4}
        detected = not logic.extract_counts_match(actual, deliberately_wrong_expected)
        print(f"NEGATIVE_CONTROL|altered_expected_products=4|actual_products=3|mismatch_detected={detected}")
        self.assertTrue(detected)


class AppHeadlessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.products = pd.read_csv(ROOT / "serving" / "L1" / "products.csv", dtype={"parent_asin": "string"})
        cls.app_path = str(ROOT / "app" / "streamlit_app.py")

    def create_l1_app(self):
        app = AppTest.from_file(self.app_path, default_timeout=60).run()
        self.assertFalse(app.exception)
        app.selectbox(key="run_select").set_value("L1").run()
        self.assertFalse(app.exception)
        return app

    def test_low_volume_product_shows_t08_warning(self):
        low = self.products.loc[self.products["review_count"] < 20].iloc[0]
        app = self.create_l1_app()
        app.selectbox(key="product_select").set_value(str(low["parent_asin"])).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("trop faible pour tirer des conclusions" in str(item.value) for item in app.warning))

    def test_normal_product_shows_counts_and_explanatory_text(self):
        normal = self.products.loc[self.products["review_count"] >= 20].iloc[0]
        app = self.create_l1_app()
        app.selectbox(key="product_select").set_value(str(normal["parent_asin"])).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(item.label == "Avis" for item in app.metric))
        all_markdown = "\n".join(str(item.value) for item in app.markdown)
        self.assertIn("Les étoiles sont les notes déclarées par les clients", all_markdown)
        self.assertIn("Les seuils sont des filtres d’affichage", all_markdown)
        app.checkbox(key="show_global").set_value(True).run()
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()

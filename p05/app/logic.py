"""Pure data helpers shared by the local restitution app and its tests."""
import pandas as pd


def low_volume_flag(count, threshold):
    if count is None or pd.isna(count):
        return None
    return int(count) < int(threshold)


def filter_products(products, minimum_reviews):
    return products.loc[products["review_count"] >= int(minimum_reviews)].copy()


def top_k_terms(terms, product_id, k):
    selected = terms.loc[terms["parent_asin"] == product_id].copy()
    selected = selected.sort_values(["tfidf", "term"], ascending=[False, True], kind="mergesort")
    return selected.head(int(k)).reset_index(drop=True)


def class_distribution(low, neutral, high):
    counts = {"Basse (1–2)": int(low), "Neutre (3)": int(neutral), "Haute (4–5)": int(high)}
    total = sum(counts.values())
    return pd.DataFrame([
        {"Classe": label, "Effectif": count, "Part": count / total if total else 0.0}
        for label, count in counts.items()
    ])


def complete_month_series(monthly, global_monthly, product_id):
    """Add explicit missing calendar months as NaN so charts retain visible gaps."""
    product = monthly.loc[monthly["parent_asin"] == product_id].copy()
    if product.empty:
        return pd.DataFrame(columns=["month", "review_count", "rating_avg", "global_review_count",
                                     "global_rating_avg"])
    product["month"] = product["month"].astype(str)
    calendar = pd.DataFrame({"month": pd.period_range(product["month"].min(),
                                                       product["month"].max(), freq="M").astype(str)})
    series = calendar.merge(product[["month", "review_count", "rating_avg"]], on="month", how="left")
    series = series.merge(global_monthly[["month", "review_count", "rating_avg"]].rename(
        columns={"review_count": "global_review_count", "rating_avg": "global_rating_avg"}),
        on="month", how="left")
    return series


def format_six(value):
    return f"{float(value):.6f}"


def extract_counts_match(actual, expected):
    return actual == expected

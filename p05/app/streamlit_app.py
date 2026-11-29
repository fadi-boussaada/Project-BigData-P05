"""Local Streamlit interface over the pre-exported serving extracts."""
import json
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SERVING = ROOT / "serving"
RUN_ORDER = ("L0", "L1", "L2", "FULL")
SAMPLING_LABELS = {
    "L0": "jeu de contrôle fictif",
    "L1": "échantillon déterministe par produit de 1 %, avant déduplication",
    "L2": "échantillon déterministe par produit de 10 %, avant déduplication",
    "FULL": "corpus complet nettoyé",
}
APP_DIR = ROOT / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from logic import class_distribution, complete_month_series, filter_products, top_k_terms


@st.cache_data(show_spinner=False)
def load_run(run_id):
    folder = SERVING / run_id
    products = pd.read_csv(folder / "products.csv", dtype={"parent_asin": "string"})
    terms = pd.read_csv(folder / "top_terms.csv", dtype={"parent_asin": "string", "term": "string"})
    monthly = pd.read_csv(folder / "monthly.csv", dtype={"parent_asin": "string", "month": "string"})
    global_monthly = pd.read_csv(folder / "global_monthly.csv", dtype={"month": "string"})
    info = json.loads((folder / "run_info.json").read_text(encoding="utf-8"))
    products = products.sort_values(["review_count", "parent_asin"], ascending=[False, True], kind="mergesort")
    return products, terms, monthly, global_monthly, info


st.set_page_config(page_title="Tendances des avis Appliances", layout="wide")
st.title("Tendances des avis — Appliances")
st.caption("Exploration locale des sorties MapReduce publiées dans Iceberg.")

available_runs = [run for run in RUN_ORDER if (SERVING / run / "run_info.json").is_file()]
if not available_runs:
    st.error("Aucun extrait disponible dans p05/serving. Produisez les extraits avant de lancer l’application.")
    st.stop()

default_run = "L1" if "L1" in available_runs else available_runs[0]
with st.sidebar:
    st.header("Filtres")
    run_id = st.selectbox("Lot", available_runs, index=available_runs.index(default_run), key="run_select")
    minimum_reviews = st.slider("Nombre minimal d’avis (filtre d’affichage)", 1, 200, 20, key="minimum_reviews")
    top_k = st.slider("Nombre de termes caractéristiques", 1, 10, 10, key="top_k")
    low_volume_threshold = st.slider("Seuil de faible volume mensuel", 1, 50, 5, key="low_volume_threshold")
    show_global = st.checkbox("Afficher la moyenne mensuelle globale", value=False, key="show_global")

products, terms, monthly, global_monthly, info = load_run(run_id)
sampling = info.get("sampling_description") or SAMPLING_LABELS[run_id]
first_month = info.get("date_range", {}).get("first_month", "—")
last_month = info.get("date_range", {}).get("last_month", "—")
st.info(
    f"**Lot {run_id}** · {len(products):,} produits avec avis · "
    f"{int(info['reviews_kept']):,} avis conservés · Échantillonnage : {sampling} · "
    f"Période : {first_month} à {last_month}.\n\n"
    "Les statistiques présentées proviennent des sorties MapReduce stockées dans les tables Iceberg."
)

st.subheader("Sélection du produit")
eligible = filter_products(products, minimum_reviews)
st.caption(f"{len(eligible):,} produits atteignent le seuil d’affichage; le sélecteur conserve tous les produits.")
st.dataframe(eligible[["parent_asin", "review_count"]].head(25), hide_index=True,
             width="stretch", height=220)

product_ids = products["parent_asin"].astype(str).tolist()
review_by_product = dict(zip(products["parent_asin"].astype(str), products["review_count"].astype(int)))
selected_id = st.selectbox(
    "Produit (parent_asin)", product_ids,
    format_func=lambda product_id: f"{product_id} — {review_by_product[product_id]:,} avis",
    key="product_select",
)
selected = products.loc[products["parent_asin"] == selected_id].iloc[0]
product_reviews = int(selected["review_count"])
if product_reviews < minimum_reviews:
    st.warning(f"Ce produit compte {product_reviews:,} avis, sous le seuil d’affichage de {minimum_reviews}. L’échantillon est trop faible pour tirer des conclusions solides.")

product_months = monthly.loc[monthly["parent_asin"] == selected_id]
counts = product_months[["low_count", "neutral_count", "high_count"]].sum()
class_data = class_distribution(counts["low_count"], counts["neutral_count"], counts["high_count"])
metric_cols = st.columns(3)
metric_cols[0].metric("Avis", f"{product_reviews:,}")
metric_cols[1].metric("Mois observés", f"{int(selected['month_count']):,}")
metric_cols[2].metric("Note moyenne", f"{float(selected['rating_avg']):.2f} / 5")

left, right = st.columns(2)
with left:
    st.subheader("Classes de notes")
    st.bar_chart(class_data, x="Classe", y="Part", horizontal=True, color="#4477AA")
    st.dataframe(class_data, hide_index=True, width="stretch")
with right:
    st.subheader(f"Top-{top_k} des termes caractéristiques")
    selected_terms = top_k_terms(terms, selected_id, top_k)
    st.bar_chart(selected_terms, x="term", y="tfidf", horizontal=True, color="#4477AA")
    st.dataframe(selected_terms[["term", "tf_raw", "df", "tfidf"]], hide_index=True,
                 width="stretch")

st.subheader("Évolution mensuelle")
series = complete_month_series(monthly, global_monthly, selected_id)
series["product_low_volume"] = series["review_count"].map(
    lambda count: None if pd.isna(count) else int(count) < low_volume_threshold)
series["Volume sous le seuil"] = series["review_count"].where(series["product_low_volume"] == True)
series["Volume au seuil"] = series["review_count"].where(series["product_low_volume"] == False)
st.caption("Barres ambres : volume produit sous le seuil; barres vertes : seuil atteint. Les mois sans avis sont des lacunes, jamais des zéros.")
st.bar_chart(series, x="month", y=["Volume sous le seuil", "Volume au seuil"],
             color=["#D28B00", "#39815A"], stack=True, height=260)
line_data = series.set_index("month")[["rating_avg"]].rename(columns={"rating_avg": "Moyenne du produit"})
if show_global:
    line_data["Moyenne globale (référence)"] = series["global_rating_avg"].to_numpy()
st.line_chart(line_data, color=["#2463A6", "#C3C8CE"][:len(line_data.columns)], height=260)

st.subheader("Repères de lecture")
st.markdown(
    "- L’IDF est relatif au corpus Appliances et à sa composition; ce n’est pas une mesure de polarité.\n"
    "- Les étoiles sont les notes déclarées par les clients, pas une vérité terrain de sentiment.\n"
    "- Une évolution mensuelle ne prouve pas l’effet d’une action commerciale non documentée.\n"
    "- Les seuils sont des filtres d’affichage.\n"
    "- Les effectifs affichés sont les comptes qui sous-tendent chaque statistique."
)

with st.expander("Provenance et limites"):
    st.write(f"Lot : `{run_id}` · N produits avec tokens : `{info['n_products']:,}`")
    st.write(f"Paramètres d’affichage : seuil produit {minimum_reviews}, Top-K {top_k}, seuil mensuel {low_volume_threshold}.")
    st.write("Tables sources : " + ", ".join(f"`{name}`" for name in info["source_tables"]))
    st.write(f"Date d’export : `{info['export_date']}` · période : `{first_month}` à `{last_month}`")
    st.write("Limites : catalogue Hadoop sans coordination multi-écrivain; cluster mono-nœud; l’application lit des extraits locaux et ne lit pas Iceberg en direct.")

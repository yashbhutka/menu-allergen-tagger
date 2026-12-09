import streamlit as st
import pandas as pd
import re
from pathlib import Path

st.set_page_config(page_title="Menu Allergen Tagger", page_icon="🥗", layout="wide")

st.title("🥗 Menu Allergen Tagger")
st.caption("Automatically classify menu dishes and send uncertain entries for human review.")

NON_VEG = [
    "chicken", "murgh", "mutton", "gosht", "keema", "fish", "meen",
    "prawn", "jhinga", "shrimp", "crab", "pork", "beef", "lamb",
    "anchovy", "bacon", "seafood", "shawarma"
]
EGG = ["egg", "anda", "bhurji"]
VEG_MARKERS = [
    "paneer", "dal", "lentil", "chole", "rajma", "aloo", "potato",
    "veg", "vegetable", "idli", "dosa", "upma", "poha", "pongal",
    "naan", "roti", "rice", "momos", "kheer", "halwa", "cake",
    "pasta", "salad", "fries", "burger", "pav", "vada", "soup",
    "kofta", "paratha", "puri", "chaas", "lassi", "pesto"
]
NUTS = [
    "cashew", "kaju", "almond", "badam", "peanut", "groundnut",
    "pistachio", "pista", "walnut", "hazelnut", "pine nut", "nuts",
    "nut paste", "poppy seeds"
]
DAIRY = [
    "milk", "cream", "butter", "ghee", "cheese", "paneer", "curd",
    "yoghurt", "yogurt", "whey", "mozzarella", "parmesan", "feta",
    "buttermilk"
]
GLUTEN = [
    "wheat", "maida", "flour", "semolina", "suji", "rava", "bread",
    "bun", "pav", "naan", "roti", "pita", "pasta", "noodles",
    "crouton", "crust", "bhature", "paratha", "sev"
]
NEGATIVE = {
    "nuts": ["no nuts", "nut free", "without nuts", "peanut free", "no peanuts"],
    "dairy": ["dairy free", "no dairy", "without dairy", "vegan", "milk free"],
    "gluten": ["gluten free", "no gluten", "without gluten", "wheat free"],
}

def has_term(text, terms):
    return any(re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", text) for term in terms)

def diet_tag(text):
    if has_term(text, NON_VEG):
        return "non-veg", True
    if has_term(text, EGG):
        return "egg", True
    if has_term(text, VEG_MARKERS):
        return "veg", True
    return "", False

def allergen_tag(text, allergen, terms):
    positive = has_term(text, terms)
    negated = any(p in text for p in NEGATIVE[allergen])
    if positive and negated:
        return "", False
    if positive:
        return "yes", True
    if negated:
        return "no", True
    if len(text.split()) >= 5:
        return "no", True
    return "", False

def tag_dish(row):
    name = str(row.get("dish_name", "") or "").strip().lower()
    desc = str(row.get("description", "") or "").strip().lower()
    text = f"{name} {desc}"
    diet, diet_ok = diet_tag(text)
    nuts, nuts_ok = allergen_tag(text, "nuts", NUTS)
    dairy, dairy_ok = allergen_tag(text, "dairy", DAIRY)
    gluten, gluten_ok = allergen_tag(text, "gluten", GLUTEN)
    enough_description = len(desc.split()) >= 2
    generic = name in {"special rice", "house special biryani", "mixed starter platter"}
    review = not (diet_ok and nuts_ok and dairy_ok and gluten_ok and enough_description) or generic
    if review:
        return {"id": row["id"], "diet": "", "nuts": "", "dairy": "", "gluten": "", "needs_review": "yes"}
    return {"id": row["id"], "diet": diet, "nuts": nuts, "dairy": dairy, "gluten": gluten, "needs_review": "no"}

def process_menu(frame):
    required = ["id", "restaurant", "dish_name", "description", "price"]
    missing = [c for c in required if c not in frame.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    results = pd.DataFrame([tag_dish(row) for row in frame.to_dict("records")])
    return results[["id", "diet", "nuts", "dairy", "gluten", "needs_review"]]

def to_csv_bytes(frame):
    return frame.to_csv(index=False).encode("utf-8")

with st.sidebar:
    st.header("Upload menu")
    uploaded = st.file_uploader("Upload menu.csv", type=["csv"])
    st.markdown("---")
    st.caption("Expected columns: id, restaurant, dish_name, description, price")
    st.caption("You can also use the included sample menu.csv.")

if uploaded is not None:
    try:
        menu = pd.read_csv(uploaded, encoding="utf-8-sig")
        source_name = uploaded.name
    except Exception as exc:
        st.error(f"Could not read the CSV: {exc}")
        st.stop()
else:
    sample_path = Path(__file__).parent / "menu.csv"
    if sample_path.exists():
        menu = pd.read_csv(sample_path, encoding="utf-8-sig")
        source_name = "included menu.csv"
    else:
        st.info("Upload your menu.csv to get started.")
        st.stop()

try:
    tags = process_menu(menu)
except Exception as exc:
    st.error(str(exc))
    st.stop()

review = tags[tags["needs_review"] == "yes"].copy()
automatic = tags[tags["needs_review"] == "no"].copy()

st.success(f"Loaded {len(menu)} dishes from {source_name}")
c1, c2, c3 = st.columns(3)
c1.metric("Total dishes", len(tags))
c2.metric("Automatically tagged", len(automatic))
c3.metric("Needs human review", len(review))

tab1, tab2, tab3 = st.tabs(["📋 All tags", "👤 Review queue", "📊 Summary"])
with tab1:
    st.subheader("Generated tags")
    st.dataframe(tags, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download tags.csv", to_csv_bytes(tags), "tags.csv", "text/csv")
with tab2:
    st.subheader("Dishes requiring human verification")
    st.warning("Review these dishes before publishing allergy or dietary information.")
    st.dataframe(review, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download review_queue.csv", to_csv_bytes(review), "review_queue.csv", "text/csv")
with tab3:
    st.subheader("Tagging report")
    left, right = st.columns(2)
    with left:
        st.markdown("**Review status**")
        st.bar_chart(tags["needs_review"].value_counts())
    with right:
        st.markdown("**Diet labels among automatically tagged dishes**")
        if not automatic.empty:
            st.bar_chart(automatic["diet"].value_counts())
        else:
            st.info("No dishes were automatically tagged.")
    st.markdown("**Allergen label counts (automatically tagged dishes)**")
    if not automatic.empty:
        counts = pd.DataFrame({
            "Allergen": ["Nuts", "Dairy", "Gluten"],
            "Yes": [(automatic[x] == "yes").sum() for x in ["nuts", "dairy", "gluten"]],
            "No": [(automatic[x] == "no").sum() for x in ["nuts", "dairy", "gluten"]],
        }).set_index("Allergen")
        st.bar_chart(counts)

st.divider()
st.caption("Safety note: this is a conservative keyword-based prototype, not a certified allergy detector. 'No' means no matching ingredient evidence was found in the supplied text; it does not guarantee absence of hidden ingredients or kitchen cross-contact. Human verification is essential.")

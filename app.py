from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
sys.path.insert(0, str(BASE_DIR))
from src.recommender import AttractionRecommender
from src.hotel_utils import prepare_hotel_display_types

st.set_page_config(
    page_title="India Tourism Explorer | AI Recommendations",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.6rem; padding-bottom: 2.5rem; max-width: 1320px;}
    .hero {padding: 1.25rem 1.5rem; border-radius: 16px; background: linear-gradient(115deg, rgba(25,94,120,.18), rgba(16,120,93,.10)); border: 1px solid rgba(120,150,160,.25); margin-bottom: 1rem;}
    .hero h1 {margin: 0 0 .3rem 0;}
    .muted {color: #777; font-size: .9rem;}
    div[data-testid="stMetric"] {background: rgba(120,140,150,.08); border: 1px solid rgba(120,140,150,.18); padding: .7rem .85rem; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_csv(filename: str) -> pd.DataFrame:
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Could not find {path}")
    return pd.read_csv(path, low_memory=False)


@st.cache_resource(show_spinner="Preparing the recommendation model...")
def get_recommender(attractions_df: pd.DataFrame) -> AttractionRecommender:
    return AttractionRecommender(attractions_df)


def clean_options(series: pd.Series) -> list[str]:
    values = series.dropna().astype(str).str.strip()
    return sorted(v for v in values.unique().tolist() if v and v.casefold() not in {"nan", "none"})


def format_price(value) -> str:
    try:
        if pd.isna(value):
            return "Not listed in source"
        return f"₹{float(value):,.0f}"
    except (TypeError, ValueError):
        return "Not listed in source"


try:
    attractions = load_csv("attractions_clean.csv")
    hotels = prepare_hotel_display_types(load_csv("hotels_master_cleaned.csv"))
    travel_services = load_csv("travel_services_clean.csv")
except Exception as exc:
    st.error(f"Dataset loading failed: {exc}")
    st.stop()

st.markdown("""
<div class="hero">
  <h1>🧭 India Tourism Explorer</h1>
  <div>Discover attractions, find accommodation, and explore tourism service providers — with ML-powered destination recommendations.</div>
</div>
""", unsafe_allow_html=True)
st.caption("College ML project demonstration · Dataset snapshots are historical and do not provide live booking or availability.")

tab_overview, tab_recommend, tab_hotels, tab_services, tab_about = st.tabs([
    "🏠 Overview", "✨ Discover with ML", "🏨 Hotels", "🚕 Travel Services", "ℹ️ Project Info"
])

with tab_overview:
    st.subheader("Tourism platform at a glance")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tourist attractions", f"{len(attractions):,}")
    c2.metric("Hotel listings", f"{len(hotels):,}")
    c3.metric("Travel providers", f"{len(travel_services):,}")
    c4.metric("Hotel source platforms", f"{hotels['Source_Platform'].nunique():,}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Attractions by category")
        chart = attractions["attraction_type"].fillna("Not specified").value_counts().head(10)
        st.bar_chart(chart, height=330)
    with right:
        st.markdown("#### Travel provider categories")
        chart = travel_services["service_type"].fillna("Not specified").value_counts()
        st.bar_chart(chart, height=330)

    st.markdown("#### Hotel listings by source")
    st.bar_chart(hotels["Source_Platform"].value_counts(), height=220)
    st.info(
        "Hotel prices are present only for the 580 MakeMyTrip records in this combined dataset. "
        "Booking.com and Cleartrip rows provide property information but no comparable nightly price in the supplied files."
    )

with tab_recommend:
    st.subheader("Find attractions that match your interests")
    st.write("Choose interests and constraints. The ML engine compares your preference text with attraction descriptions.")
    significance_options = clean_options(attractions["significance"])
    type_options = clean_options(attractions["attraction_type"])
    state_options = clean_options(attractions["state"])
    time_options = ["Any time", "Morning", "Afternoon", "Evening", "Night"]

    with st.form("recommendation_form"):
        row1a, row1b = st.columns(2)
        with row1a:
            selected_interests = st.multiselect(
                "What are you interested in?",
                significance_options,
                default=[x for x in ["Historical", "Nature"] if x in significance_options],
                help="Examples: Historical, Religious, Nature, Wildlife, Adventure."
            )
        with row1b:
            selected_types = st.multiselect(
                "Preferred attraction types (optional)", type_options,
                help="Examples: Temple, Beach, Fort, Museum, National Park."
            )
        row2a, row2b, row2c = st.columns(3)
        with row2a:
            state_choice = st.selectbox("State", ["Any state"] + state_options)
        with row2b:
            if state_choice == "Any state":
                city_options = clean_options(attractions["city"])
            else:
                city_options = clean_options(attractions.loc[attractions["state"] == state_choice, "city"])
            city_choice = st.selectbox("City", ["Any city"] + city_options)
        with row2c:
            visit_time = st.selectbox("Preferred visit time", time_options)
        row3a, row3b = st.columns([2, 1])
        with row3a:
            keywords = st.text_input("Extra keywords (optional)", placeholder="e.g. architecture, wildlife, peaceful, trekking")
        with row3b:
            max_budget = st.number_input("Maximum entry fee (₹)", min_value=0, max_value=100000, value=500, step=50)
        include_unknown = st.checkbox("Include attractions with unknown/conflicting entry fee", value=False)
        top_n = st.slider("Number of recommendations", min_value=3, max_value=10, value=5)
        submitted = st.form_submit_button("✨ Recommend attractions", type="primary", use_container_width=True)

    if submitted:
        try:
            recommender = get_recommender(attractions)
            results = recommender.recommend(
                interests=selected_interests,
                attraction_types=selected_types,
                keywords=keywords,
                preferred_time=visit_time,
                state=state_choice,
                city=city_choice,
                max_budget=float(max_budget),
                include_unknown_cost=include_unknown,
                top_n=top_n,
            )
            if results.empty:
                st.warning("No attractions match all these constraints. Try increasing the budget or removing a location/time filter.")
            else:
                st.success(f"Found {len(results)} recommendations, ranked by content similarity.")
                csv_bytes = results.to_csv(index=False).encode("utf-8-sig")
                st.download_button("Download recommendations (CSV)", csv_bytes, "my_tourism_recommendations.csv", "text/csv")
                for _, item in results.iterrows():
                    with st.container(border=True):
                        title_col, score_col = st.columns([4, 1])
                        with title_col:
                            st.markdown(f"#### {item['attraction_name']}")
                            st.caption(f"{item['city']}, {item['state']} · {item['attraction_type']} · {item['significance']}")
                        with score_col:
                            st.metric("Content match", f"{item['similarity_score'] * 100:.1f}%")
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Google rating", f"{item['google_rating']:.1f}/5" if pd.notna(item.get("google_rating")) else "Not listed")
                        m2.metric("Entry fee", format_price(item.get("entrance_fee_inr")))
                        duration = item.get("visit_duration_hours")
                        if pd.notna(duration):
                            duration_value = float(duration)
                            duration_label = "hour" if duration_value == 1 else "hours"
                            duration_text = f"{duration_value:g} {duration_label}"
                        else:
                            duration_text = "Not listed"
                        m3.metric("Visit duration", duration_text)

                        best_time = item.get("best_time_to_visit")
                        if pd.isna(best_time) or str(best_time).strip().casefold() in {"", "nan", "none"}:
                            best_time = "Not listed"
                        m4.metric("Best time", str(best_time))

                        quality_note = item.get("data_quality_note")
                        if pd.notna(quality_note) and str(quality_note).strip().casefold() not in {"", "nan", "none"}:
                            st.caption(f"Data note: {quality_note}")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Recommendation error: {exc}")
    else:
        st.info("Select your preferences and click **Recommend attractions**. This recommendation engine uses TF-IDF and cosine similarity, not a trained classifier.")

    with st.expander("How does the ML recommendation work?"):
        st.markdown("""
        1. **Text preparation:** attraction name, city, state, type, significance and best visit time are combined into a text profile.
        2. **TF-IDF:** converts the text profiles into numerical vectors and gives more weight to informative terms.
        3. **User query:** your selected interests, preferred attraction types and keywords are converted using the same vectorizer.
        4. **Cosine similarity:** measures the angle-based similarity between your preference vector and each attraction vector.
        5. **Filtering:** state, city, entry-fee budget and visit time constraints are applied before returning the top matches.

        The displayed match score is a content-similarity score, **not a probability or model accuracy**.
        """)

with tab_hotels:
    st.subheader("Explore hotel listings")
    st.caption("Search and filter the historical hotel catalogue. It does not check live room availability or make bookings.")
    price_count = int(pd.to_numeric(hotels["Price_Per_Night_INR"], errors="coerce").notna().sum())
    st.info(f"Nightly price is available for {price_count:,} of {len(hotels):,} hotel records. Price filtering excludes listings without a source price.")

    h1, h2, h3 = st.columns(3)
    with h1:
        h_state = st.selectbox("Filter by state", ["Any state"] + clean_options(hotels["State"]), key="hotel_state")
    with h2:
        city_source = hotels if h_state == "Any state" else hotels[hotels["State"] == h_state]
        h_city = st.selectbox("Filter by city/location", ["Any location"] + clean_options(city_source["City"]), key="hotel_city")
    with h3:
        h_sources = st.multiselect("Source platform", clean_options(hotels["Source_Platform"]), default=clean_options(hotels["Source_Platform"]))

    h4, h5, h6 = st.columns(3)
    with h4:
        h_search = st.text_input("Hotel name / locality search", key="hotel_search")
    with h5:
        use_price = st.checkbox("Apply maximum price filter", value=False)
        max_price = st.number_input("Maximum listed price per night (₹)", min_value=0, max_value=200000, value=10000, step=500, disabled=not use_price)
    with h6:
        min_rating = st.select_slider("Minimum standardized rating", options=[0.0, 1.0, 2.0, 3.0, 3.5, 4.0, 4.5], value=0.0)

    filtered_h = hotels.copy()
    if h_state != "Any state":
        filtered_h = filtered_h[filtered_h["State"] == h_state]
    if h_city != "Any location":
        filtered_h = filtered_h[filtered_h["City"] == h_city]
    if h_sources:
        filtered_h = filtered_h[filtered_h["Source_Platform"].isin(h_sources)]
    else:
        filtered_h = filtered_h.iloc[0:0]
    if h_search.strip():
        q = h_search.strip().casefold()
        search_cols = ["Hotel_Name", "City", "State", "Locality", "Address", "Landmark"]
        text_mask = pd.Series(False, index=filtered_h.index)
        for col in search_cols:
            if col in filtered_h:
                text_mask |= filtered_h[col].fillna("").astype(str).str.casefold().str.contains(q, regex=False)
        filtered_h = filtered_h[text_mask]
    if use_price:
        prices = pd.to_numeric(filtered_h["Price_Per_Night_INR"], errors="coerce")
        filtered_h = filtered_h[prices.notna() & prices.le(max_price)]
    if min_rating > 0:
        ratings = pd.to_numeric(filtered_h["Rating_5_Scale"], errors="coerce")
        filtered_h = filtered_h[ratings.notna() & ratings.ge(min_rating)]

    st.write(f"**{len(filtered_h):,}** matching hotel records")
    display_cols = ["Hotel_Name", "City", "State", "Locality", "Property_Type", "Star_Rating", "Rating_5_Scale", "Price_Per_Night_INR", "Source_Platform", "Potential_Duplicate_Flag"]
    display_cols = [c for c in display_cols if c in filtered_h.columns]
    show_h = filtered_h[display_cols].head(100).copy()
    if "Price_Per_Night_INR" in show_h:
        show_h["Price_Per_Night_INR"] = show_h["Price_Per_Night_INR"].map(format_price)
    st.dataframe(show_h, use_container_width=True, hide_index=True, height=430)
    if len(filtered_h) > 100:
        st.caption("Showing the first 100 matching rows. Download the full filtered result below.")
    st.download_button("Download filtered hotels (CSV)", filtered_h.to_csv(index=False).encode("utf-8-sig"), "filtered_hotels.csv", "text/csv")
    st.caption("Ratings originate from different source platforms. Check the Rating_Source field before making direct comparisons. Potential duplicate flags are review candidates, not confirmed duplicates.")

with tab_services:
    st.subheader("Find travel and tourism service providers")
    st.caption("This is a historical directory of approved provider listings, not a live-verified directory.")
    s1, s2, s3 = st.columns(3)
    with s1:
        s_state = st.selectbox("State", ["Any state"] + clean_options(travel_services["state"]), key="service_state")
    with s2:
        city_source_s = travel_services if s_state == "Any state" else travel_services[travel_services["state"] == s_state]
        s_city = st.selectbox("City", ["Any city"] + clean_options(city_source_s["city"]), key="service_city")
    with s3:
        s_type = st.selectbox("Provider category", ["All categories"] + clean_options(travel_services["service_type"]), key="service_type")
    s_search = st.text_input("Search provider name or address", key="service_search")
    filtered_s = travel_services.copy()
    if s_state != "Any state":
        filtered_s = filtered_s[filtered_s["state"] == s_state]
    if s_city != "Any city":
        filtered_s = filtered_s[filtered_s["city"] == s_city]
    if s_type != "All categories":
        filtered_s = filtered_s[filtered_s["service_type"] == s_type]
    if s_search.strip():
        q = s_search.strip().casefold()
        mask = filtered_s["provider_name"].fillna("").str.casefold().str.contains(q, regex=False) | filtered_s["address"].fillna("").str.casefold().str.contains(q, regex=False)
        filtered_s = filtered_s[mask]
    st.write(f"**{len(filtered_s):,}** matching provider records")
    svc_cols = ["provider_name", "service_type", "city", "state", "phone", "email", "address"]
    st.dataframe(filtered_s[svc_cols].head(100), use_container_width=True, hide_index=True, height=430)
    st.download_button("Download filtered providers (CSV)", filtered_s.to_csv(index=False).encode("utf-8-sig"), "filtered_travel_services.csv", "text/csv")
    st.warning("The source catalogue has a 2019 reference/update period. Phone numbers, emails and provider operating status have not been independently verified.")

with tab_about:
    st.subheader("Project overview")
    st.markdown("""
    **Problem statement:** Tourists often need to search across separate sources for attractions, accommodation and travel-related services. This prototype brings these directories into one interface and adds content-based attraction recommendations.

    **Objectives**
    - Provide a single searchable interface for attractions, hotels and travel providers.
    - Recommend attractions based on tourist interests using a content-based ML technique.
    - Support location, budget, category and rating-based browsing where the datasets contain those fields.
    - Demonstrate data preprocessing, feature representation, similarity scoring and Streamlit deployment.

    **ML algorithm:** TF-IDF Vectorization + Cosine Similarity.

    **Technology:** Python, Pandas, Scikit-learn and Streamlit.
    """)
    st.markdown("#### Dataset sources and limitations")
    st.markdown("""
    - **Attractions:** [Top Indian Places to Visit — source repository](https://github.com/MAHESHPATIDAR2615/Travel-Dataset-Guide-to-India-s-Must-see-Places). Third-party curated dataset; not a complete official list.
    - **MakeMyTrip hotels:** [Kaggle dataset](https://www.kaggle.com/datasets/andrewgeorgeissac/hotel-price-data-of-cities-in-india-makemytrip).
    - **Booking.com hotels:** [Kaggle dataset](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-bookingcom). Historical crawl snapshot.
    - **Cleartrip hotels:** [Kaggle dataset](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-cleartrip). Historical crawl snapshot.
    - **Travel providers:** [Government Open Data catalogue](https://data.gov.in/). Supplied extract has a 2019 reference period.

    **Important:** Data snapshots are not live. This prototype does not provide actual hotel room availability, live prices, reservations, payments, route planning or identity verification. Dataset licences and reuse permissions should be checked before public redistribution.
    """)
    st.markdown("#### Project files")
    st.code("""India_Tourism_ML_Project/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   ├── attractions_clean.csv
│   ├── hotels_master_cleaned.csv
│   ├── travel_services_clean.csv
│   └── DATA_QUALITY_REPORT.txt
├── src/
│   └── recommender.py
└── tests/
    └── test_recommender.py""", language="text")

st.divider()
st.caption("India Tourism Explorer · ML coursework prototype · Built with Python + Streamlit")

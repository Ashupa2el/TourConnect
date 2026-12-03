from __future__ import annotations

from pathlib import Path
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from base64 import b64encode
import re
import sys
from html import escape as html_escape
from urllib.parse import quote_plus
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
sys.path.insert(0, str(BASE_DIR))
from src.recommender import AttractionRecommender
from src.hotel_utils import prepare_hotel_display_types
from src.hotel_filters import filter_hotel_listings
from src.trip_planner import build_daywise_itinerary
from src.destination_guide import filter_destination_records, destination_metrics
from src.live_data import fetch_destination_weather, weather_description, weather_icon
from src.photo_cache import (
    get_commons_photo, get_commons_image, get_commons_photo_gallery,
    clear_all_photo_caches,
)
from src.destination_catalog import (
    destination_photo_query, attraction_photo_query, attraction_photo_query_variants,
    destination_profile, best_destination_photo_query,
)
from src.ui_design import page_theme, page_css

st.set_page_config(
    page_title="India Tourism Explorer | Discover · Plan · Experience",
    layout="wide",
    initial_sidebar_state="expanded",
)


def render_notice(message, kind: str = "info") -> None:
    """Render a readable, escaped status notice independent of Streamlit alert DOM."""
    allowed_kinds = {"info", "success", "warning", "error"}
    selected_kind = kind if kind in allowed_kinds else "info"
    text = html_escape(str(message))
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = text.replace("\n", "<br>")
    st.markdown(
        f"<div class='ite-notice ite-notice--{selected_kind}' role='status'>{text}</div>",
        unsafe_allow_html=True,
    )


def render_info(message) -> None:
    render_notice(message, "info")


def render_success(message) -> None:
    render_notice(message, "success")


def render_warning(message) -> None:
    render_notice(message, "warning")


def render_error(message) -> None:
    render_notice(message, "error")

st.markdown("""
<style>
  html, body, .stApp { font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
  [data-testid="stHeader"] { background: transparent; }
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


@st.cache_data(ttl=900, show_spinner=False)
def get_cached_weather(city: str, state: str) -> dict:
    """Cache current weather for 15 minutes to keep API calls modest."""
    return fetch_destination_weather(city, state)


def get_cached_commons_photos(queries: tuple[str, ...]) -> list[dict | None]:
    """Fetch a capped set of Commons photos (max two concurrent requests).

    Validated image bytes and metadata persist in the OS cache for up to 30 days.
    Failed lookups receive a short two-minute cooldown so transient network
    errors do not hide an image for the rest of the day.
    """
    if not queries:
        return []
    with ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(get_commons_photo, queries))



def get_cached_commons_photo_galleries(
    queries: tuple[tuple[str, ...] | str, ...], max_photos: int = 3,
) -> list[list[dict]]:
    """Fetch verified galleries, trying each attraction's query variants in order.

    A failed exact-title search no longer ends the lookup: a city-qualified or
    source-name variant is tried before the card falls back to an illustration.
    Each attraction is isolated so one API error cannot discard other galleries.
    """
    if not queries:
        return []

    def load_gallery(terms: tuple[str, ...] | str) -> list[dict]:
        candidates = (terms,) if isinstance(terms, str) else tuple(terms)
        for term in candidates:
            if not str(term).strip():
                continue
            try:
                gallery = get_commons_photo_gallery(
                    str(term), max_photos=max_photos, timeout=7,
                )
            except Exception:
                continue
            if gallery:
                return gallery
        return []

    with ThreadPoolExecutor(max_workers=min(2, len(queries))) as executor:
        return list(executor.map(load_gallery, queries))


def get_cached_commons_photo(query: str) -> dict | None:
    """Fetch one verified reusable Commons photo with bounded process-local caching."""
    return get_commons_photo(query, timeout=7)



def get_cached_commons_image(image_url: str) -> bytes | None:
    """Return validated image bytes; failed downloads are retried after a short cooldown."""
    return get_commons_image(image_url, timeout=9)


def clean_options(series: pd.Series) -> list[str]:
    values = series.dropna().astype(str).str.strip()
    return sorted(v for v in values.unique().tolist() if v and v.casefold() not in {"nan", "none"})


def destination_photo_anchor(city: str, state: str, frame: pd.DataFrame | None = None) -> str:
    """Resolve a destination to a specific landmark image query, never a broad city query."""
    return best_destination_photo_query(city, state, frame if frame is not None else attractions)


def weather_material_icon(condition: str) -> str:
    """Map a model weather description to a consistent Material Symbol."""
    label = str(condition or "").casefold()
    if "thunder" in label or "storm" in label:
        return "thunderstorm"
    if "snow" in label or "sleet" in label:
        return "weather_snowy"
    if "rain" in label or "drizzle" in label or "shower" in label:
        return "rainy"
    if "cloud" in label or "overcast" in label or "fog" in label:
        return "cloud"
    if "clear" in label or "sun" in label:
        return "wb_sunny"
    return "partly_cloudy_day"


def format_price(value) -> str:
    try:
        if pd.isna(value):
            return "Price not listed"
        return f"₹{float(value):,.0f}"
    except (TypeError, ValueError):
        return "Price not listed"


def safe_text(value, fallback="Not listed") -> str:
    if value is None:
        return fallback
    try:
        if pd.isna(value):
            return fallback
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return fallback if text.casefold() in {"", "nan", "none", "na"} else text


def add_to_wishlist(bucket: str, key: str, payload: dict) -> None:
    st.session_state.setdefault(bucket, {})
    st.session_state[bucket][str(key)] = payload


def remove_from_wishlist(bucket: str, key: str) -> None:
    st.session_state.setdefault(bucket, {})
    st.session_state[bucket].pop(str(key), None)


def disable_hotel_price_filter() -> None:
    """Show matching historical hotel listings even when no source price exists."""
    st.session_state["hotel_use_price_filter_v19"] = False


def photo_credit_html(photo: dict | None) -> str:
    """Return attribution and licence links for a reusable Commons photograph."""
    if not photo:
        return ""
    artist = html_escape(safe_text(photo.get("artist"), "Wikimedia Commons contributor"))
    license_name = html_escape(safe_text(photo.get("license"), "Reuse licence"))
    source_url = html_escape(str(photo.get("source_url") or ""), quote=True)
    license_url = html_escape(str(photo.get("license_url") or ""), quote=True)
    license_link = (
        f"<a href='{license_url}' target='_blank' rel='noopener'>{license_name}</a>"
        if license_url else license_name
    )
    source_link = (
        f"<a href='{source_url}' target='_blank' rel='noopener'>Source file</a>"
        if source_url else "Wikimedia Commons"
    )
    return f"<div class='photo-credit'>Photo: {artist} · {license_link} · {source_link}</div>"


def _image_mime_type(image_bytes: bytes) -> str:
    """Identify the only raster image formats accepted by the Commons cache."""
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image_bytes[:4] == b"RIFF" and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def _photo_key(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", str(value or "photo")).strip("-")[:64] or "photo"


def _move_gallery_index(state_key: str, delta: int, count: int) -> None:
    current = int(st.session_state.get(state_key, 0))
    st.session_state[state_key] = (current + delta) % max(1, count)


@st.dialog("Destination photo gallery", width="large")
def show_photo_gallery_dialog(photos: list[dict], title: str, gallery_key: str) -> None:
    """Accessible contain-fit photo viewer; avoids the crop-prone native image overlay."""
    if not photos:
        render_info("No verified photographs are available for this place yet.")
        return
    state_key = f"ite_gallery_index_{_photo_key(gallery_key)}"
    st.session_state.setdefault(state_key, 0)
    index = int(st.session_state[state_key]) % len(photos)
    photo = photos[index]
    image_bytes = get_cached_commons_image(str(photo.get("image_url", "")))
    if not image_bytes:
        render_warning("This photograph is temporarily unavailable. Try another image in the gallery.")
    else:
        mime = _image_mime_type(image_bytes)
        data_uri = f"data:{mime};base64,{b64encode(image_bytes).decode('ascii')}"
        alt = html_escape(safe_text(photo.get("subject"), title), quote=True)
        st.markdown(
            f"<div class='ite-lightbox'><img src='{data_uri}' alt='{alt}'></div>",
            unsafe_allow_html=True,
        )
        st.markdown(photo_credit_html(photo), unsafe_allow_html=True)
    st.caption(f"{html_escape(title)} · Photograph {index + 1} of {len(photos)}")
    if len(photos) > 1:
        previous_col, next_col = st.columns(2)
        with previous_col:
            st.button(
                "Previous photo", icon=":material/chevron_left:", key=f"{state_key}_previous", width="stretch",
                on_click=_move_gallery_index, args=(state_key, -1, len(photos)),
            )
        with next_col:
            st.button(
                "Next photo", icon=":material/chevron_right:", icon_position="right", key=f"{state_key}_next", width="stretch",
                on_click=_move_gallery_index, args=(state_key, 1, len(photos)),
            )


def render_commons_photo(
    photo: dict | None, width: str = "stretch", *,
    mode: str = "card", slot_key: str = "photo",
) -> bool:
    """Render validated image bytes; Streamlit supplies the native fullscreen control."""
    if not photo or not photo.get("image_url"):
        return False
    image_bytes = get_cached_commons_image(str(photo["image_url"]))
    if not image_bytes:
        return False
    mode = mode if mode in {"hero", "card", "gallery"} else "card"
    safe_slot = _photo_key(slot_key)
    alt = safe_text(photo.get("subject"), safe_text(photo.get("title"), "Indian travel photograph"))
    with st.container(key=f"ite-photo-{mode}-{safe_slot}"):
        # Streamlit's native image toolbar opens the original image in its
        # contain-fit fullscreen viewer. Do not add a second custom button.
        st.image(image_bytes, width=width, alt=alt)
    st.markdown(photo_credit_html(photo), unsafe_allow_html=True)
    return True


def render_commons_photo_gallery(photos: list[dict] | None, title: str, gallery_key: str) -> bool:
    """Render up to three verified, attributed destination thumbnails and a custom gallery action."""
    valid_photos: list[dict] = []
    seen_urls: set[str] = set()
    for photo in photos or []:
        image_url = str(photo.get("image_url", ""))
        if not image_url or image_url in seen_urls:
            continue
        image_bytes = get_cached_commons_image(image_url)
        if not image_bytes:
            continue
        seen_urls.add(image_url)
        valid_photos.append(photo)
        if len(valid_photos) == 3:
            break
    if not valid_photos:
        return False

    columns = st.columns(len(valid_photos), gap="small")
    for index, (column, photo) in enumerate(zip(columns, valid_photos)):
        with column:
            render_commons_photo(
                photo, mode="gallery", slot_key=f"{gallery_key}-{index}",
            )
    label = "View photo gallery" if len(valid_photos) > 1 else "View photo"
    if st.button(f"{label} ({len(valid_photos)})", icon=":material/photo_library:", key=f"ite_open_gallery_{_photo_key(gallery_key)}", width="content"):
        st.session_state[f"ite_gallery_index_{_photo_key(gallery_key)}"] = 0
        show_photo_gallery_dialog(valid_photos, title, gallery_key)
    return True


def visual_fallback_html(
    title: str, subtitle: str, icon: str = "", variant: str = "explore", hero: bool = False
) -> str:
    """Render a designed editorial illustration when a reusable photo is unavailable.

    This is intentionally not an emoji placeholder or warning banner. The page
    remains readable and visually composed, while the photo source is never
    fabricated or silently replaced with an unrelated image.
    """
    allowed = {"explore", "destination", "discover", "plan", "hotels", "services", "wishlist", "about"}
    variant = variant if variant in allowed else "explore"
    size_class = " visual-fallback--hero" if hero else ""
    return (
        f"<div class='visual-fallback visual-fallback--{variant}{size_class}' role='img' "
        f"aria-label='{html_escape(str(title), quote=True)} — destination illustration'>"
        f"<div class='visual-fallback__sun'></div><div class='visual-fallback__ridge'></div>"
        f"<div class='visual-fallback__route'><i></i><i></i><i></i></div>"
        f"<div class='visual-fallback__copy'><span>INDIA TOURISM EXPLORER</span>"
        f"<strong>{html_escape(str(title))}</strong><small>{html_escape(str(subtitle))}</small></div></div>"
    )


def render_page_hero(eyebrow: str, title: str, copy: str, photo_query: str,
                     variant: str, fallback_icon: str = "") -> dict | None:
    """Render a page-specific hero while keeping the same site-wide brand system."""
    safe_variant = variant if variant in {"explore", "discover", "plan", "hotels", "services", "wishlist", "about"} else "explore"
    photo = get_cached_commons_photo(photo_query)
    photo_ready = bool(photo and get_cached_commons_image(str(photo.get("image_url", ""))))
    if not photo_ready:
        photo = None

    def image_panel(fallback_title: str, fallback_subtitle: str) -> None:
        with st.container(key=f"hero-photo-{safe_variant}"):
            if not render_commons_photo(photo, mode="hero", slot_key=f"page-{safe_variant}"):
                st.markdown(
                    visual_fallback_html(fallback_title, fallback_subtitle, fallback_icon, safe_variant, hero=True),
                    unsafe_allow_html=True,
                )

    if safe_variant == "explore":
        copy_col, photo_col = st.columns([1.12, 1], gap="large", vertical_alignment="center")
        with copy_col:
            st.markdown(
                f"<section class='editorial-hero editorial-hero--explore'><div class='editorial-hero__copy'>"
                f"<span>{html_escape(eyebrow)}</span><h1>{html_escape(title)}</h1>"
                f"<p>{html_escape(copy)}</p><div class='hero-tagline'>Discover destinations · Find experiences · Build your journey</div></div></section>",
                unsafe_allow_html=True,
            )
        with photo_col:
            image_panel("India, in every direction", "A curated visual guide to places in our catalogue")
    elif safe_variant in {"discover", "hotels", "about", "wishlist"}:
        text_col, image_col = st.columns([1.13, 1], gap="large", vertical_alignment="center")
        with text_col:
            tagline = {
                "discover": "Personalised discovery · Transparent matching · Your travel style",
                "hotels": "Explore · Compare · Choose with confidence",
                "about": "A student-built prototype connecting discovery and planning",
                "wishlist": "Your saved places · Your stays · Your draft journey",
            }[safe_variant]
            st.markdown(
                f"<section class='editorial-panel editorial-panel--{safe_variant}'><span>{html_escape(eyebrow)}</span>"
                f"<h1>{html_escape(title)}</h1><p>{html_escape(copy)}</p><div class='hero-tagline'>{tagline}</div></section>",
                unsafe_allow_html=True,
            )
        with image_col:
            image_panel(title, "A visual guide to your next Indian journey")
    elif safe_variant == "plan":
        text_col, image_col = st.columns([1.14, 1], gap="large", vertical_alignment="center")
        with text_col:
            st.markdown(
                f"<section class='editorial-panel editorial-panel--plan'><span>{html_escape(eyebrow)}</span>"
                f"<h1>{html_escape(title)}</h1><p>{html_escape(copy)}</p>"
                f"<div class='plan-steps'><b>01 · Choose</b><b>02 · Arrange</b><b>03 · Save</b></div></section>",
                unsafe_allow_html=True,
            )
        with image_col:
            image_panel("Your journey, your pace", "Build a day-wise draft from the attraction catalogue")
    elif safe_variant == "services":
        copy_col, photo_col = st.columns([1.13, 1], gap="large", vertical_alignment="center")
        with copy_col:
            st.markdown(
                f"<section class='service-editorial-copy'><span>{html_escape(eyebrow)}</span><h1>{html_escape(title)}</h1>"
                f"<p>{html_escape(copy)}</p><div class='service-shortcuts'><b>Tour operators</b><b>Transport</b><b>Adventure</b></div></section>",
                unsafe_allow_html=True,
            )
        with photo_col:
            image_panel("Local knowledge, better journeys", "Browse the historical tourism-service directory")
    return photo

def render_attraction_photo_card(item: pd.Series, photo: dict | None, key_prefix: str) -> None:
    """Render a consistent image-first attraction card with source attribution."""
    name = safe_text(item.get("attraction_name"))
    city = safe_text(item.get("city"))
    state = safe_text(item.get("state"))
    if not render_commons_photo(photo, mode="card", slot_key=f"attraction-{_photo_key(name)}"):
        st.markdown(visual_fallback_html(name, f"{city}, {state}", "", "discover"), unsafe_allow_html=True)
    st.markdown(f"#### {html_escape(name)}")
    st.caption(f"{city}, {state} · {safe_text(item.get('attraction_type'))}")


PAGE_OPTIONS = [
    "Explore India", "Destination Guide", "AI Discover", "Plan My Trip",
    "Hotels & Stays", "Travel Services", "My Wishlist", "About",
]

PAGE_ICONS = {
    # Filled, familiar Material Symbols keep the sidebar visually consistent.
    "Explore India": "travel_explore",
    "Destination Guide": "map",
    "AI Discover": "manage_search",
    "Plan My Trip": "route",
    "Hotels & Stays": "hotel",
    "Travel Services": "directions_bus",
    "My Wishlist": "bookmark",
    "About": "info",
}


def set_active_page(page: str) -> None:
    """Set the current page for the button-based site navigation."""
    if page in PAGE_OPTIONS:
        st.session_state["active_page"] = page


def navigate_to(page: str) -> None:
    """Switch the main page; every in-app CTA uses this callback."""
    set_active_page(page)


def toggle_appearance() -> None:
    """Switch between the two app-owned appearance palettes."""
    current = st.session_state.get("ite_appearance_mode", "Light")
    st.session_state["ite_appearance_mode"] = "Light" if current == "Dark" else "Dark"


def set_theme(theme_key: str) -> None:
    if theme_key not in THEME_PRESETS:
        return
    st.session_state["rec_interests"] = THEME_PRESETS[theme_key]
    st.session_state["active_theme_label"] = theme_key
    set_active_page("AI Discover")


def set_destination(state: str, city: str) -> None:
    st.session_state["rec_state"] = state
    st.session_state["rec_city"] = city
    # Set the actual widget keys as well, so an already-used selectbox updates.
    st.session_state["rec_state_widget"] = state
    st.session_state["rec_city_widget"] = city
    st.session_state["active_destination_label"] = f"{city}, {state}"
    set_active_page("AI Discover")


def set_plan_destination(state: str, city: str) -> None:
    """Carry a selected attraction city into the trip-planner form."""
    st.session_state["plan_state"] = state
    st.session_state["plan_city"] = city
    set_active_page("Plan My Trip")


def set_destination_guide(state: str, city: str) -> None:
    """Open the dedicated destination guide for a selected city."""
    st.session_state["destination_state"] = state
    st.session_state["destination_city"] = city
    st.session_state["destination_pair_widget"] = (city, state)
    set_active_page("Destination Guide")


def set_hotel_destination(state: str, city: str) -> None:
    """Pre-fill the hotel directory for a destination when the source has listings."""
    st.session_state["hotel_state_v19"] = state
    st.session_state["hotel_city_v19"] = city
    set_active_page("Hotels & Stays")


def set_services_destination(state: str, city: str) -> None:
    """Pre-fill the service directory for a destination."""
    st.session_state["service_state"] = state
    st.session_state["service_city"] = city
    set_active_page("Travel Services")


THEME_PRESETS = {
    "Heritage & History": ["Historical", "Architectural", "Cultural"],
    "Spiritual Journeys": ["Religious", "Spiritual"],
    "Nature Escapes": ["Nature", "Scenic", "Botanical"],
    "Wildlife Trails": ["Wildlife", "Environmental", "Nature"],
    "Adventure Seekers": ["Adventure", "Trekking", "Sports"],
    "Culture & Local Life": ["Cultural", "Food", "Shopping", "Artistic"],
}

for key, default in {
    "wishlist_attractions": {}, "wishlist_hotels": {}, "saved_itinerary": [],
    "rec_interests": ["Historical", "Nature"], "rec_state": "Any state",
    "rec_city": "Any city", "active_theme_label": "", "active_destination_label": "",
    "active_page": "Explore India",
    "destination_state": "", "destination_city": "",
    "show_destination_gallery": False,
    "ite_appearance_mode": "Dark",
    "weather_snapshot": None, "weather_snapshot_key": None, "weather_error": "",
}.items():
    st.session_state.setdefault(key, default)

# Upgrade sessions from v1.14's three-way selector to the two-state toggle.
if st.session_state.get("ite_appearance_mode") not in {"Light", "Dark"}:
    st.session_state["ite_appearance_mode"] = "Dark"

try:
    attractions = load_csv("attractions_clean.csv")
    hotels = prepare_hotel_display_types(load_csv("hotels_master_cleaned.csv"))
    travel_services = load_csv("travel_services_clean.csv")
except Exception as exc:
    render_error(f"Dataset loading failed: {exc}")
    st.stop()

# Shared options are prepared once for every page that needs travel interests.
# This prevents Plan My Trip from depending on whether AI Discover was visited first.
significance_options = clean_options(attractions["significance"])
type_options = clean_options(attractions["attraction_type"])

# Keep saved items in session state, not in a server-side user account.

header_brand, header_theme = st.columns([12.0, 0.75], gap="small", vertical_alignment="center")
with header_brand:
    st.markdown("""
    <header class="site-masthead" aria-label="India Tourism Explorer">
      <div class="site-masthead__mark" aria-hidden="true">
        <svg viewBox="0 0 48 48" role="presentation" focusable="false">
          <circle cx="24" cy="24" r="17.5" fill="none" stroke="#E8C77B" stroke-width="2.2"/>
          <path d="M31.5 13.5 26.1 26.1 13.5 32.5 18.9 19.9Z" fill="#F7F1E4" stroke="#F7F1E4" stroke-linejoin="round" stroke-width="1.1"/>
          <circle cx="24" cy="24" r="2.1" fill="#E8C77B"/>
        </svg>
      </div>
      <div class="site-masthead__copy">
        <div class="site-masthead__eyebrow">INDIA · TRAVEL DISCOVERY</div>
        <div class="site-masthead__title">India Tourism Explorer</div>
      </div>
      <div class="site-masthead__side-note">Discover thoughtfully. Plan confidently.</div>
    </header>
    """, unsafe_allow_html=True)
with header_theme:
    appearance_mode = st.session_state.get("ite_appearance_mode", "Light")
    target_mode = "Dark" if appearance_mode != "Dark" else "Light"
    theme_icon = ":material/dark_mode:" if target_mode == "Dark" else ":material/light_mode:"
    st.button(
        " ", key="ite_toggle_appearance", icon=theme_icon, icon_position="left",
        help=f"Switch to {target_mode.lower()} mode", on_click=toggle_appearance,
        type="secondary", width="stretch",
    )
st.markdown(
    "<div class='site-status-line'>Student ML prototype · Historical data snapshots · No live booking or availability</div>",
    unsafe_allow_html=True,
)
current_page = st.session_state.get("active_page", PAGE_OPTIONS[0])
if current_page not in PAGE_OPTIONS:
    current_page = PAGE_OPTIONS[0]
active_page = current_page

# Inject the current page's design tokens before rendering the sidebar and page.
page_palette = page_theme(active_page)
appearance_mode = st.session_state.get("ite_appearance_mode", "Light")
st.markdown(f"<style>{page_css(page_palette, appearance_mode)}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
      <div class="sidebar-brand-kicker">YOUR JOURNEY</div>
      <div class="sidebar-brandname">Explore India</div>
      <div class="sidebar-brandtag">Destinations · Stays · Experiences</div>
    </div>
    <div class="sidebar-nav-label">MAIN MENU</div>
    """, unsafe_allow_html=True)
    for page_index, page in enumerate(PAGE_OPTIONS):
        st.button(
            page, key=f"navigation_{page_index}", icon=f":material/{PAGE_ICONS[page]}:",
            icon_position="left", type="primary" if page == active_page else "secondary", width="stretch",
            on_click=set_active_page, args=(page,),
        )
    st.markdown("<div class='sidebar-footer'>DISCOVER · PLAN · EXPERIENCE</div>", unsafe_allow_html=True)
st.session_state["active_page"] = active_page

st.divider()

# ----------------------------- EXPLORE INDIA -----------------------------
if active_page == "Explore India":
    render_page_hero(
        "DISCOVER INDIA, ONE PLACE AT A TIME", "Find a place that feels like you.",
        "Explore heritage cities, spiritual journeys, nature escapes and local culture. Save places now and turn them into a trip plan when you are ready.",
        destination_photo_anchor("Agra", "Uttar Pradesh", attractions), "explore", "",
    )
    home_actions = st.columns(3)
    for col, label, target, key, icon_name in [
        (home_actions[0], "Discover destinations", "AI Discover", "home_discover", "explore"),
        (home_actions[1], "Build a trip plan", "Plan My Trip", "home_plan", "luggage"),
        (home_actions[2], "Find a place to stay", "Hotels & Stays", "home_stays", "hotel"),
    ]:
        with col:
            st.button(label, key=key, icon=f":material/{icon_name}:", width="stretch", on_click=navigate_to, args=(target,))

    st.markdown('<div class="section-eyebrow">START WITH WHAT YOU LOVE</div>', unsafe_allow_html=True)
    st.header("Explore by experience")
    st.caption("Choose a travel mood to pre-fill the recommendation experience. Fine-tune your preferences in AI Discover.")
    theme_items = [
        ("Heritage & History", "account_balance", "Forts, palaces, monuments and living history"),
        ("Spiritual Journeys", "temple_hindu", "Temples, monasteries and sacred places"),
        ("Nature Escapes", "landscape", "Lakes, hills, waterfalls and scenic places"),
        ("Wildlife Trails", "pets", "National parks, sanctuaries and biodiversity"),
        ("Adventure Seekers", "hiking", "Trekking, outdoor activities and exploration"),
        ("Culture & Local Life", "theater_comedy", "Art, food, markets and cultural places"),
    ]
    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for col, (label, icon_name, description) in zip(cols, theme_items[row_start:row_start + 3]):
            with col:
                with st.container(border=True):
                    st.markdown(f"### :material/{icon_name}: {label}")
                    st.caption(description)
                    st.button("Explore this theme", icon=":material/arrow_forward:", key=f"theme_{row_start}_{label}", width="stretch",
                              on_click=set_theme, args=(label,))
    if st.session_state.get("active_theme_label"):
        render_success(f"{st.session_state['active_theme_label']} selected. Your AI Discover preferences are ready.")

    st.divider()
    st.markdown('<div class="section-eyebrow">FIND YOUR NEXT DESTINATION</div>', unsafe_allow_html=True)
    st.header("Cities to explore")
    st.caption("Ranked by the number of places in our catalogue, not by an official tourism ranking.")
    destination_summary = (
        attractions.groupby(["state", "city"], dropna=False)
        .agg(attraction_count=("attraction_id", "count"), top_rating=("google_rating", "max"))
        .reset_index().sort_values(["attraction_count", "top_rating"], ascending=False)
    )
    top_destinations = destination_summary.head(6).reset_index(drop=True)
    destination_photo_queries = tuple(
        destination_photo_anchor(safe_text(row["city"]), safe_text(row["state"]), attractions)
        for _, row in top_destinations.iterrows()
    )
    with st.spinner("Finding destination photographs with verified reuse details..."):
        destination_photos = get_cached_commons_photos(destination_photo_queries) if destination_photo_queries else []

    # Keep each destination card inside its own responsive column. A two-column
    # rhythm prevents the featured-attractions section from competing for width.
    for row_start in range(0, len(top_destinations), 2):
        dest_cols = st.columns(2, gap="large")
        for col, row_index in zip(dest_cols, range(row_start, min(row_start + 2, len(top_destinations)))):
            item = top_destinations.iloc[row_index]
            photo = destination_photos[row_index] if row_index < len(destination_photos) else None
            city_name, state_name = safe_text(item["city"]), safe_text(item["state"])
            with col:
                with st.container(border=True):
                    if not render_commons_photo(photo, mode="card", slot_key=f"city-{_photo_key(city_name)}"):
                        profile = destination_profile(city_name, state_name)
                        st.markdown(visual_fallback_html(city_name, state_name, profile.get("icon", ""), "explore"), unsafe_allow_html=True)
                    st.markdown(f"<div class='destination-card-title'>{html_escape(city_name)}</div>", unsafe_allow_html=True)
                    st.caption(state_name)
                    st.markdown(f"<div class='destination-count'><strong>{int(item['attraction_count'])}</strong><span>places in our catalogue</span></div>", unsafe_allow_html=True)
                    st.button("Explore destination", icon=":material/arrow_forward:", key=f"dest_{row_index}_{city_name}", width="stretch",
                              on_click=set_destination_guide, args=(state_name, city_name))

    if st.session_state.get("active_destination_label"):
        render_success(f"Destination selected: {st.session_state['active_destination_label']}. Open AI Discover to personalise your places.")

    st.divider()
    st.markdown('<div class="section-eyebrow">A LITTLE INSPIRATION</div>', unsafe_allow_html=True)
    st.header("Highly rated attractions")
    featured = attractions.copy()
    featured["google_rating"] = pd.to_numeric(featured["google_rating"], errors="coerce")
    featured = featured.dropna(subset=["google_rating"]).sort_values("google_rating", ascending=False).head(3).reset_index(drop=True)
    featured_queries = tuple(
        attraction_photo_query(safe_text(item["attraction_name"]), safe_text(item["city"]), safe_text(item["state"]))
        for _, item in featured.iterrows()
    )
    featured_photos = get_cached_commons_photos(featured_queries) if featured_queries else []
    featured_cols = st.columns(3, gap="medium")
    for col, (index, item) in zip(featured_cols, featured.iterrows()):
        photo = featured_photos[index] if index < len(featured_photos) else None
        name = safe_text(item["attraction_name"])
        city_name, state_name = safe_text(item["city"]), safe_text(item["state"])
        with col:
            with st.container(border=True):
                if not render_commons_photo(photo, mode="card", slot_key=f"featured-{_photo_key(name)}"):
                    st.markdown(visual_fallback_html(name, f"{city_name}, {state_name}", "", "discover"), unsafe_allow_html=True)
                st.markdown(f"#### {html_escape(name)}")
                st.caption(f"{city_name}, {state_name} · {safe_text(item['attraction_type'])}")
                st.markdown(f":material/star: **{float(item['google_rating']):.1f}/5** <span class='small-note'>Source dataset rating</span>", unsafe_allow_html=True)
                attr_id = str(item["attraction_id"])
                st.button("Save place", icon=":material/favorite_border:", key=f"home_save_{attr_id}", width="stretch", on_click=add_to_wishlist,
                          args=("wishlist_attractions", attr_id, {
                              "id": attr_id, "name": name, "city": city_name, "state": state_name,
                              "type": safe_text(item["attraction_type"]), "rating": float(item["google_rating"]),
                          }))
                st.button("Plan around this place", icon=":material/route:", key=f"home_plan_{attr_id}", width="stretch",
                          on_click=set_plan_destination, args=(state_name, city_name))

    st.divider()
    st.markdown('<div class="section-eyebrow">LIVE TRAVEL CONTEXT</div>', unsafe_allow_html=True)
    st.header("Weather for your destination")
    st.caption("Current conditions and a five-day forecast from Open-Meteo. Values are model-based and require an internet connection.")
    weather_city_pairs = list(
        attractions[["city", "state"]].dropna().astype(str).drop_duplicates()
        .sort_values(["state", "city"]).itertuples(index=False, name=None)
    )
    default_pair = next((pair for pair in weather_city_pairs if pair[0].casefold() == "delhi"),
                        weather_city_pairs[0] if weather_city_pairs else ("Delhi", "Delhi"))
    wcol1, wcol2 = st.columns([3, 1])
    with wcol1:
        selected_weather_pair = st.selectbox(
            "Weather destination", weather_city_pairs, index=weather_city_pairs.index(default_pair),
            format_func=lambda pair: f"{pair[0]}, {pair[1]}", key="weather_destination_pair",
        ) if weather_city_pairs else default_pair
    with wcol2:
        st.write("")
        refresh_weather = st.button("Refresh weather", icon=":material/refresh:", key="refresh_weather", width="stretch")
    weather_key = tuple(selected_weather_pair)
    if refresh_weather:
        get_cached_weather.clear()
        st.session_state["weather_snapshot_key"] = None
    if st.session_state.get("weather_snapshot_key") != weather_key or refresh_weather:
        try:
            with st.spinner(f"Getting current conditions for {weather_key[0]}..."):
                st.session_state["weather_snapshot"] = get_cached_weather(*weather_key)
            st.session_state["weather_snapshot_key"] = weather_key
            st.session_state["weather_error"] = ""
        except Exception as exc:
            st.session_state["weather_snapshot"] = None
            st.session_state["weather_snapshot_key"] = weather_key
            st.session_state["weather_error"] = str(exc)
    live_weather = st.session_state.get("weather_snapshot")
    if live_weather and st.session_state.get("weather_snapshot_key") == weather_key:
        with st.container(border=True):
            wx_title, wx_temp = st.columns([2.2, 1])
            with wx_title:
                weather_symbol = safe_text(live_weather.get("icon"), weather_material_icon(live_weather["condition"]))
                st.markdown(f"### :material/{weather_symbol}: {live_weather['condition']}")
                st.markdown(f"**{live_weather['city']}, {live_weather['state']}**")
                st.caption(f"Updated: {live_weather['updated_at']} · {live_weather['timezone']}")
            with wx_temp:
                st.metric("Temperature", f"{float(live_weather['temperature_c']):.1f} °C")
                st.caption(f"Feels like {float(live_weather['feels_like_c']):.1f} °C")
            wm1, wm2, wm3 = st.columns(3)
            wm1.metric("Humidity", f"{live_weather['humidity_pct']}%" if live_weather.get("humidity_pct") is not None else "—")
            wm2.metric("Wind", f"{live_weather['wind_kmh']} km/h" if live_weather.get("wind_kmh") is not None else "—")
            wm3.metric("Precipitation", f"{live_weather['precipitation_mm']} mm" if live_weather.get("precipitation_mm") is not None else "—")
            with st.expander("View five-day forecast and city map"):
                forecast = pd.DataFrame(live_weather.get("forecast", []))
                if not forecast.empty:
                    st.line_chart(forecast.set_index("Date")[["High °C", "Low °C"]].apply(pd.to_numeric, errors="coerce"))
                    st.dataframe(forecast, width="stretch", hide_index=True)
                st.map(pd.DataFrame([{"lat": live_weather["latitude"], "lon": live_weather["longitude"]}]), zoom=8)
            st.caption(f"Weather by Open-Meteo · {safe_text(live_weather.get('location_source'))} · Model-based values, not guaranteed station observations.")
            st.markdown("[Open-Meteo source and licence](https://open-meteo.com/)")
    elif st.session_state.get("weather_error"):
        render_info("Weather is temporarily unavailable. Other destination, recommendation, hotel and provider features remain usable. "
                + safe_text(st.session_state["weather_error"], "Network or service error"))

    st.divider()
    st.markdown('<div class="section-eyebrow">YOUR NEXT STEP</div>', unsafe_allow_html=True)
    st.header("From discovery to a journey")
    flow_cols = st.columns(4)
    flow_steps = [
        ("01", "Discover", "Get attraction ideas matched to your interests.", "AI Discover", "Open AI Discover", "auto_awesome"),
        ("02", "Plan", "Arrange a draft itinerary over your chosen days.", "Plan My Trip", "Build my itinerary", "route"),
        ("03", "Stay", "Browse historical hotel listings by city and budget.", "Hotels & Stays", "Explore stays", "hotel"),
        ("04", "Connect", "Explore tourism operators and transport providers.", "Travel Services", "Find travel services", "commute"),
    ]
    for col, (num, title, desc, target_page, button_label, icon_name) in zip(flow_cols, flow_steps):
        with col:
            with st.container(border=True):
                st.markdown(f"<div class='section-eyebrow'>{num}</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='flow-title'>{title}</div>", unsafe_allow_html=True)
                st.caption(desc)
                st.button(button_label, icon=f":material/{icon_name}:", key=f"flow_nav_{num}", width="stretch", on_click=navigate_to, args=(target_page,))

# ----------------------------- DESTINATION GUIDE -----------------------------
elif active_page == "Destination Guide":
    available_pairs = (
        attractions[["city", "state"]].dropna().astype(str).drop_duplicates()
        .sort_values(["state", "city"]).itertuples(index=False, name=None)
    )
    available_pairs = list(available_pairs)
    preferred_pair = (
        st.session_state.get("destination_city", ""),
        st.session_state.get("destination_state", ""),
    )
    if preferred_pair not in available_pairs and available_pairs:
        preferred_pair = available_pairs[0]
    if not available_pairs:
        render_warning("No destination records are available in the attraction dataset.")
        st.stop()

    st.markdown('<div class="section-eyebrow">DESTINATION GUIDE · INDIA</div>', unsafe_allow_html=True)
    selected_pair = st.selectbox(
        "Choose a destination", available_pairs,
        index=available_pairs.index(preferred_pair),
        format_func=lambda pair: f"{pair[0]}, {pair[1]}",
        key="destination_pair_widget",
    )
    guide_city, guide_state = selected_pair[0], selected_pair[1]
    st.session_state["destination_city"] = guide_city
    st.session_state["destination_state"] = guide_state

    city_attractions = filter_destination_records(attractions, guide_city, guide_state, "city", "state")
    city_hotels = filter_destination_records(hotels, guide_city, guide_state, "City", "State")
    city_services = filter_destination_records(travel_services, guide_city, guide_state, "city", "state")
    metrics = destination_metrics(city_attractions)
    profile = destination_profile(guide_city, guide_state)
    guide_photo = get_cached_commons_photo(destination_photo_anchor(guide_city, guide_state, city_attractions) or profile.get("anchor", ""))

    hero_image_col, hero_copy_col = st.columns([1.08, 1.12], gap="large", vertical_alignment="center")
    with hero_image_col:
        with st.container(key="destination-hero-photo"):
            if not render_commons_photo(guide_photo, mode="hero", slot_key="destination-guide"):
                st.markdown(
                    visual_fallback_html(guide_city, guide_state, profile.get("icon", ""), "destination", hero=True),
                    unsafe_allow_html=True,
                )
    with hero_copy_col:
        st.markdown(
            f"<section class='guide-copy-panel'><div class='kicker'>{html_escape(profile.get('eyebrow', 'DESTINATION GUIDE · INDIA'))}</div>"
            f"<h1>{html_escape(guide_city)}</h1><p>{html_escape(guide_state)}, India · {html_escape(profile.get('intro', 'Explore this destination using the records in our project catalogue.'))}</p></section>",
            unsafe_allow_html=True,
        )
        # Keep the action buttons visually separate from the destination hero card.
        st.markdown("<div class='guide-action-spacer' aria-hidden='true'></div>", unsafe_allow_html=True)
        st.button("Discover attractions", icon=":material/explore:", key="guide_ai_discover", type="primary", width="stretch",
                  on_click=set_destination, args=(guide_state, guide_city))
        st.button("Plan a trip here", icon=":material/luggage:", key="guide_plan_trip", width="stretch",
                  on_click=set_plan_destination, args=(guide_state, guide_city))
        official_url = profile.get("official_url")
        if official_url:
            st.markdown(f"[Official tourism information ↗]({official_url})")
        maps_query = quote_plus(f"{guide_city}, {guide_state}, India")
        st.markdown(f"[Open {html_escape(guide_city)} in Google Maps ↗](https://www.google.com/maps/search/?api=1&query={maps_query})")

    st.markdown('<div class="destination-section"><strong>Destination at a glance</strong><span class="line"></span></div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Attractions in catalogue", f"{metrics['attraction_count']:,}")
    m2.metric("Average source rating", f"{metrics['average_rating']:.1f}/5" if metrics["average_rating"] is not None else "Not listed")
    m3.metric("Hotel listings", f"{len(city_hotels):,}")
    m4.metric("Travel-service records", f"{len(city_services):,}")
    st.caption("These counts describe records in the supplied datasets. They are not a complete official inventory or a tourism ranking.")

    st.markdown('<div class="destination-section"><strong>Places to explore</strong><span class="line"></span></div>', unsafe_allow_html=True)
    st.caption("Attraction information, source ratings and entry fees are shown only where present in the supplied catalogue.")
    attraction_view = city_attractions.copy()
    if "google_rating" in attraction_view.columns:
        attraction_view["google_rating"] = pd.to_numeric(attraction_view["google_rating"], errors="coerce")
        attraction_view = attraction_view.sort_values("google_rating", ascending=False, na_position="last")
    attraction_view = attraction_view.head(9).reset_index(drop=True)
    if attraction_view.empty:
        render_info("No attraction records were found for this destination in our current catalogue.")
    else:
        photo_queries = tuple(
            attraction_photo_query(safe_text(row.get("attraction_name")), guide_city, guide_state)
            for _, row in attraction_view.iterrows()
        )
        with st.spinner("Checking landmark photographs and reuse licences..."):
            attraction_photos = get_cached_commons_photos(photo_queries)
        for row_start in range(0, len(attraction_view), 3):
            image_cols = st.columns(3, gap="large")
            for col, row_index in zip(image_cols, range(row_start, min(row_start + 3, len(attraction_view)))):
                place = attraction_view.iloc[row_index]
                photo = attraction_photos[row_index] if row_index < len(attraction_photos) else None
                place_name = safe_text(place.get("attraction_name"))
                with col:
                    with st.container(border=True):
                        if not render_commons_photo(photo, mode="card", slot_key=f"guide-attraction-{_photo_key(place_name)}"):
                            st.markdown(visual_fallback_html(place_name, f"{guide_city}, {guide_state}", "", "destination"), unsafe_allow_html=True)
                        st.markdown(f"#### {html_escape(place_name)}")
                        st.caption(f"{safe_text(place.get('attraction_type'))} · {safe_text(place.get('significance'))}")
                        p_rating = pd.to_numeric(pd.Series([place.get("google_rating")]), errors="coerce").iloc[0]
                        rating_label = f"{p_rating:.1f}/5" if pd.notna(p_rating) else "Rating not listed"
                        fee_label = format_price(place.get("entrance_fee_inr"))
                        st.markdown(
                            f"<div class='attraction-facts'><span>{html_escape(rating_label)}</span><span>{html_escape(fee_label)}</span></div>",
                            unsafe_allow_html=True,
                        )
                        duration = pd.to_numeric(pd.Series([place.get("visit_duration_hours")]), errors="coerce").iloc[0]
                        duration_text = f"{duration:g} {'hour' if duration == 1 else 'hours'}" if pd.notna(duration) else "Duration not listed"
                        st.caption(f"Best time: {safe_text(place.get('best_time_to_visit'))} · Visit duration: {duration_text}")
                        with st.expander("Visitor information"):
                            st.write(safe_text(place.get("significance"), "No description provided in the source dataset."))
                            st.write(f"Established: {safe_text(place.get('establishment_year'))}")
                            st.write(f"Weekly off: {safe_text(place.get('weekly_off'))}")
                            if photo:
                                st.markdown(f"[Image source and licence ↗]({photo['source_url']})")
                        attraction_id = str(place.get("attraction_id", place_name))
                        st.button("Save place", icon=":material/favorite_border:", key=f"guide_save_{attraction_id}", width="stretch",
                                  on_click=add_to_wishlist, args=("wishlist_attractions", attraction_id, {
                                      "id": attraction_id, "name": place_name, "city": guide_city, "state": guide_state,
                                      "type": safe_text(place.get("attraction_type")),
                                      "rating": float(p_rating) if pd.notna(p_rating) else None,
                                  }))
                        place_map = quote_plus(f"{place_name}, {guide_city}, {guide_state}, India")
                        st.markdown(f"[View on Google Maps ↗](https://www.google.com/maps/search/?api=1&query={place_map})")

    st.markdown('<div class="destination-section"><strong>Where to stay</strong><span class="line"></span></div>', unsafe_allow_html=True)
    if not city_hotels.empty:
        st.caption(f"{len(city_hotels):,} hotel listings match this destination in the supplied historical snapshots. No live availability is provided.")
        hotel_view = city_hotels.copy()
        hotel_view["_sort_rating"] = pd.to_numeric(hotel_view.get("Rating_5_Scale"), errors="coerce")
        hotel_view = hotel_view.sort_values("_sort_rating", ascending=False, na_position="last").head(6).reset_index(drop=True)
        for row_start in range(0, len(hotel_view), 3):
            hcols = st.columns(3, gap="large")
            for col, row_index in zip(hcols, range(row_start, min(row_start + 3, len(hotel_view)))):
                hotel = hotel_view.iloc[row_index]
                with col:
                    with st.container(border=True):
                        st.markdown(f"#### {html_escape(safe_text(hotel.get('Hotel_Name')))}")
                        st.caption(f"{safe_text(hotel.get('Property_Type'))} · {safe_text(hotel.get('Source_Platform'))}")
                        rating = pd.to_numeric(pd.Series([hotel.get("Rating_5_Scale")]), errors="coerce").iloc[0]
                        st.markdown(f"**Source rating:** {rating:.1f}/5" if pd.notna(rating) else "**Source rating:** Not listed")
                        st.markdown(f"**{format_price(hotel.get('Price_Per_Night_INR'))}** <span class='small-note'>per night in historical source data</span>", unsafe_allow_html=True)
                        hid = str(hotel.get("Hotel_ID"))
                        st.button("Save stay", icon=":material/favorite_border:", key=f"guide_save_hotel_{hid}", width="stretch",
                                  on_click=add_to_wishlist, args=("wishlist_hotels", hid, {
                                      "id": hid, "name": safe_text(hotel.get("Hotel_Name")), "city": guide_city,
                                      "state": guide_state, "type": safe_text(hotel.get("Property_Type")),
                                      "price": safe_text(hotel.get("Price_Per_Night_INR")),
                                      "rating": safe_text(hotel.get("Rating_5_Scale")),
                                      "source": safe_text(hotel.get("Source_Platform")),
                                  }))
        st.button("Explore all stays in this city", icon=":material/hotel:", key="guide_all_hotels", on_click=set_hotel_destination,
                  args=(guide_state, guide_city))
    else:
        render_info("No hotel records in our current snapshot match this city exactly. Browse other destinations in the Hotels & Stays directory.")
        st.button("Browse all hotel listings", icon=":material/hotel:", key="guide_browse_hotels", on_click=navigate_to, args=("Hotels & Stays",))

    st.markdown('<div class="destination-section"><strong>Local travel and tourism services</strong><span class="line"></span></div>', unsafe_allow_html=True)
    if not city_services.empty:
        st.caption(f"{len(city_services):,} historical provider records match this city and state. Contact details have not been independently verified.")
        service_view = city_services.head(6).reset_index(drop=True)
        for row_start in range(0, len(service_view), 3):
            service_cols = st.columns(3, gap="large")
            for col, row_index in zip(service_cols, range(row_start, min(row_start + 3, len(service_view)))):
                service = service_view.iloc[row_index]
                with col:
                    with st.container(border=True):
                        st.markdown(f"#### {html_escape(safe_text(service.get('provider_name')))}")
                        st.markdown(f"<span class='provider-type-pill'>{html_escape(safe_text(service.get('service_type')))}</span>", unsafe_allow_html=True)
                        st.caption(safe_text(service.get("address")))
                        with st.expander("Contact details in historical source"):
                            st.write(f"Phone: {safe_text(service.get('phone'))}")
                            st.write(f"Email: {safe_text(service.get('email'))}")
                            st.caption("Reference extract from 2019. Independently verify details before use.")
        st.button("Explore all providers in this city", icon=":material/arrow_forward:", key="guide_all_services", on_click=set_services_destination,
                  args=(guide_state, guide_city))
    else:
        render_info("No provider record in the current historical directory matches this city exactly.")

    st.markdown('<div class="destination-section"><strong>Weather and practical planning</strong><span class="line"></span></div>', unsafe_allow_html=True)
    st.caption("Check current model-based conditions and a five-day forecast. This requires internet access and uses approximate city-centre coordinates only when geocoding cannot resolve a known destination.")
    guide_weather_key = (guide_city, guide_state)
    if st.button("Check destination weather", icon=":material/wb_sunny:", key="guide_weather_button", type="primary"):
        try:
            with st.spinner(f"Checking weather for {guide_city}..."):
                guide_weather = get_cached_weather(guide_city, guide_state)
            st.session_state["guide_weather_snapshot"] = guide_weather
            st.session_state["guide_weather_key"] = guide_weather_key
            st.session_state["guide_weather_error"] = ""
        except Exception as exc:
            st.session_state["guide_weather_snapshot"] = None
            st.session_state["guide_weather_key"] = guide_weather_key
            st.session_state["guide_weather_error"] = str(exc)
    guide_weather = st.session_state.get("guide_weather_snapshot")
    if guide_weather and st.session_state.get("guide_weather_key") == guide_weather_key:
        with st.container(border=True):
            wc1, wc2, wc3, wc4 = st.columns(4)
            wc1.metric("Conditions", guide_weather["condition"])
            wc2.metric("Temperature", f"{float(guide_weather['temperature_c']):.1f} °C")
            wc3.metric("Humidity", f"{guide_weather['humidity_pct']}%" if guide_weather.get("humidity_pct") is not None else "—")
            wc4.metric("Wind", f"{guide_weather['wind_kmh']} km/h" if guide_weather.get("wind_kmh") is not None else "—")
            forecast_df = pd.DataFrame(guide_weather.get("forecast", []))
            if not forecast_df.empty:
                st.line_chart(forecast_df.set_index("Date")[["High °C", "Low °C"]].apply(pd.to_numeric, errors="coerce"))
            st.caption(f"Updated {guide_weather['updated_at']} · {safe_text(guide_weather.get('location_source'))} · Open-Meteo model-based data")
    elif st.session_state.get("guide_weather_error") and st.session_state.get("guide_weather_key") == guide_weather_key:
        render_info(f"Weather is temporarily unavailable; other destination features remain usable. {safe_text(st.session_state['guide_weather_error'])}")

    st.markdown('<div class="destination-section"><strong>Continue planning</strong><span class="line"></span></div>', unsafe_allow_html=True)
    next1, next2, next3 = st.columns(3)
    with next1:
        st.button("Personalise attractions", icon=":material/auto_awesome:", key="guide_next_discover", width="stretch",
                  on_click=set_destination, args=(guide_state, guide_city))
    with next2:
        st.button("Build a day-wise itinerary", icon=":material/calendar_month:", key="guide_next_plan", width="stretch",
                  on_click=set_plan_destination, args=(guide_state, guide_city))
    with next3:
        st.button("Explore accommodation", icon=":material/hotel:", key="guide_next_stays", width="stretch",
                  on_click=set_hotel_destination, args=(guide_state, guide_city))
    st.caption("Destination content is assembled from the supplied datasets and live weather/image sources. Historical listings are not a booking confirmation.")

# ----------------------------- AI DISCOVER -----------------------------
elif active_page == "AI Discover":
    render_page_hero(
        "YOUR INTERESTS, OUR DESTINATION IDEAS", "Discover places beyond the usual list.",
        "Choose what you enjoy. The content-based recommendation engine compares your interests with the attraction catalogue and ranks relevant places.",
        destination_photo_anchor("Jaipur", "Rajasthan", attractions), "discover", "",
    )
    st.markdown('<div class="section-eyebrow">Personalised discovery</div>', unsafe_allow_html=True)
    st.header("Find places that fit your travel style")
    st.write("Tell us what you enjoy. The content-based ML engine ranks attractions by text similarity, then applies your location and budget filters.")
    state_options = clean_options(attractions["state"])
    time_options = ["Any time", "Morning", "Afternoon", "Evening", "Night"]
    # Keep preselected theme values valid for the current source dataset.
    st.session_state["rec_interests"] = [x for x in st.session_state["rec_interests"] if x in significance_options]

    with st.form("recommendation_form"):
        selected_interests = st.multiselect("What are you interested in?", significance_options, key="rec_interests")
        selected_types = st.multiselect("Preferred attraction types (optional)", type_options)
        row2a, row2b, row2c = st.columns(3)
        with row2a:
            state_default = st.session_state["rec_state"] if st.session_state["rec_state"] in state_options else "Any state"
            state_choice = st.selectbox("State", ["Any state"] + state_options,
                                        index=(1 + state_options.index(state_default)) if state_default in state_options else 0,
                                        key="rec_state_widget")
        with row2b:
            city_options = clean_options(attractions.loc[attractions["state"] == state_choice, "city"]) if state_choice != "Any state" else clean_options(attractions["city"])
            city_default = st.session_state["rec_city"] if st.session_state["rec_city"] in city_options else "Any city"
            city_choice = st.selectbox("City", ["Any city"] + city_options,
                                       index=(1 + city_options.index(city_default)) if city_default in city_options else 0,
                                       key="rec_city_widget")
        with row2c:
            visit_time = st.selectbox("Preferred visit time", time_options)
        row3a, row3b = st.columns([2, 1])
        with row3a:
            keywords = st.text_input("Extra keywords (optional)", placeholder="e.g. architecture, wildlife, peaceful, trekking")
        with row3b:
            max_budget = st.number_input("Maximum entry fee per attraction (₹)", min_value=0, max_value=100000, value=500, step=50)
        include_unknown = st.checkbox("Include attractions with unknown/conflicting entry fee", value=False)
        top_n = st.slider("Number of recommendations", min_value=3, max_value=10, value=5)
        submitted = st.form_submit_button("Find my matches", icon=":material/search:", type="primary", width="stretch")

    if submitted:
        try:
            recommender = get_recommender(attractions)
            results = recommender.recommend(
                interests=selected_interests, attraction_types=selected_types, keywords=keywords,
                preferred_time=visit_time, state=state_choice, city=city_choice,
                max_budget=float(max_budget), include_unknown_cost=include_unknown, top_n=top_n,
            )
            if results.empty:
                render_warning("No attractions match all selected constraints. Try a higher budget or remove a filter.")
            else:
                render_success(f"Found {len(results)} matching attractions. Results are ranked by content similarity.")
                st.download_button("Download recommendation list (CSV)", results.to_csv(index=False).encode("utf-8-sig"),
                                   "my_tourism_recommendations.csv", "text/csv")
                st.caption("Each result includes up to three reusable, subject-matched photographs where the source catalogue provides them. Photographer and licence credits are shown below each image.")
                # Fetch images for every displayed recommendation, not only the
                # first six rows. The result count is capped at ten by the UI.
                photo_rows = results
                rec_photo_queries = tuple(
                    attraction_photo_query_variants(
                        safe_text(row['attraction_name']),
                        safe_text(row['city']), safe_text(row['state']),
                    )
                    for _, row in photo_rows.iterrows()
                )
                with st.spinner("Curating destination photographs for your matches..."):
                    rec_galleries = get_cached_commons_photo_galleries(rec_photo_queries, max_photos=3) if rec_photo_queries else []
                photo_by_id = {str(row.get("attraction_id", row["attraction_name"])): rec_galleries[i]
                               for i, (_, row) in enumerate(photo_rows.iterrows())}
                globally_seen_photo_urls: set[str] = set()
                for result_index, (_, item) in enumerate(results.iterrows()):
                    attr_id = str(item.get("attraction_id", item["attraction_name"]))
                    with st.container(border=True):
                        rec_gallery = photo_by_id.get(attr_id, [])
                        unique_gallery = []
                        for photo in rec_gallery:
                            photo_url = str(photo.get("image_url", ""))
                            if photo_url and photo_url not in globally_seen_photo_urls:
                                globally_seen_photo_urls.add(photo_url)
                                unique_gallery.append(photo)
                        if not render_commons_photo_gallery(
                            unique_gallery, safe_text(item.get("attraction_name")), f"recommendation-{attr_id}"
                        ):
                            st.markdown(visual_fallback_html(safe_text(item.get("attraction_name")),
                                f"{safe_text(item.get('city'))}, {safe_text(item.get('state'))}", "", "discover"), unsafe_allow_html=True)
                        title_col, score_col = st.columns([4, 1])
                        with title_col:
                            st.subheader(safe_text(item["attraction_name"]))
                            st.caption(f"{safe_text(item['city'])}, {safe_text(item['state'])} · {safe_text(item['attraction_type'])} · {safe_text(item['significance'])}")
                        with score_col:
                            st.metric("Content match", f"{item['similarity_score'] * 100:.1f}%")
                        m1, m2, m3, m4 = st.columns(4)
                        rating = pd.to_numeric(pd.Series([item.get("google_rating")]), errors="coerce").iloc[0]
                        m1.metric("Google rating", f"{rating:.1f}/5" if pd.notna(rating) else "Not listed")
                        m2.metric("Entry fee", format_price(item.get("entrance_fee_inr")))
                        duration = pd.to_numeric(pd.Series([item.get("visit_duration_hours")]), errors="coerce").iloc[0]
                        duration_text = (f"{duration:g} {'hour' if duration == 1 else 'hours'}" if pd.notna(duration) else "Not listed")
                        m3.metric("Visit duration", duration_text)
                        m4.metric("Best time", safe_text(item.get("best_time_to_visit")))
                        st.button("Save to my wishlist", icon=":material/favorite_border:", key=f"rec_save_{attr_id}", on_click=add_to_wishlist,
                                  args=("wishlist_attractions", attr_id, {
                                      "id": attr_id, "name": safe_text(item["attraction_name"]),
                                      "city": safe_text(item["city"]), "state": safe_text(item["state"]),
                                      "type": safe_text(item["attraction_type"]),
                                      "rating": float(rating) if pd.notna(rating) else None,
                                  }))
                        quality_note = safe_text(item.get("data_quality_note"), fallback="")
                        if quality_note:
                            st.caption(f"Source data note: {quality_note}")
        except ValueError as exc:
            render_warning(str(exc))
        except Exception as exc:
            render_error(f"Recommendation error: {exc}")
    else:
        render_info("Select preferences and click **Find my matches**. The recommendation method is TF-IDF + cosine similarity; it is not a trained classifier.")

    with st.expander("How the ML recommendation works"):
        st.markdown("""
        1. Attraction name, city, state, type, significance and best visit time are combined into a text profile.
        2. **TF-IDF** converts each profile into a numerical vector and gives informative terms more weight.
        3. Your interests and optional keywords are transformed using the same vectorizer.
        4. **Cosine similarity** compares the preference vector with each attraction vector.
        5. State, city, entry-fee and visit-time filters are applied before the top matches are shown.

        The displayed match percentage is a text-similarity score, **not a probability or model accuracy**.
        """)

# ----------------------------- TRIP PLANNER -----------------------------
elif active_page == "Plan My Trip":
    render_page_hero(
        "MAKE THE MOST OF YOUR DAYS", "A simple plan for a more memorable journey.",
        "Choose a destination, pick your travel interests and create a day-wise draft. Your plan stays editable and can be saved to your wishlist.",
        destination_photo_anchor("Manali", "Himachal Pradesh", attractions), "plan", "",
    )
    st.markdown('<div class="section-eyebrow">Turn ideas into a plan</div>', unsafe_allow_html=True)
    st.header("Build a simple trip itinerary")
    st.write("Choose a destination, travel interests and trip length. We will distribute matching attractions into a day-wise draft you can save and review.")
    state_options_plan = clean_options(attractions["state"])
    p1, p2, p3 = st.columns(3)
    with p1:
        preferred_default_state = "Delhi" if "Delhi" in state_options_plan else state_options_plan[0]
        plan_state = st.selectbox(
            "Destination state", state_options_plan,
            index=state_options_plan.index(preferred_default_state), key="plan_state"
        )
    plan_cities = clean_options(attractions.loc[attractions["state"] == plan_state, "city"])
    with p2:
        plan_city = st.selectbox("Destination city", plan_cities, key="plan_city")
    plan_city_photo = get_cached_commons_photo(destination_photo_anchor(plan_city, plan_state, attractions))
    pc1, pc2 = st.columns([1, 1.7], gap="large")
    with pc1:
        if not render_commons_photo(plan_city_photo, mode="hero", slot_key="trip-planner-destination"):
            st.markdown(visual_fallback_html(plan_city, plan_state, "", "plan"), unsafe_allow_html=True)
    with pc2:
        st.markdown(f"### Your destination: {html_escape(plan_city)}")
        st.caption(f"{plan_state} · Draft itinerary based on the attraction catalogue")
        st.markdown(f"[Explore {html_escape(plan_city)} on Google Maps](https://www.google.com/maps/search/?api=1&query={quote_plus(f'{plan_city}, {plan_state}, India')})")
    with p3:
        trip_days = st.select_slider("Trip duration", options=[1, 2, 3, 4, 5, 6, 7], value=2, format_func=lambda x: f"{x} days")
    p4, p5 = st.columns(2)
    with p4:
        plan_interests = st.multiselect("What would you like to experience?", significance_options,
                                        default=[x for x in st.session_state["rec_interests"] if x in significance_options],
                                        key="plan_interests")
    with p5:
        plan_budget = st.number_input("Maximum entry fee per attraction (₹)", min_value=0, max_value=100000, value=1000, step=100)
    p6, p7 = st.columns(2)
    with p6:
        trip_start_date = st.date_input("Trip start date", value=date.today(), min_value=date.today(), key="plan_start_date")
    with p7:
        traveller_count = st.number_input("Number of travellers", min_value=1, max_value=20, value=2, step=1, key="plan_travellers")
    attractions_per_day = st.select_slider("Places to include per day", options=[1, 2, 3], value=2)
    plan_submit = st.button("Create my draft itinerary", icon=":material/route:", type="primary", width="stretch")

    if plan_submit:
        try:
            recommender = get_recommender(attractions)
            plan_results = recommender.recommend(
                interests=plan_interests, preferred_time="Any time", state=plan_state, city=plan_city,
                max_budget=float(plan_budget), include_unknown_cost=False,
                top_n=int(trip_days) * int(attractions_per_day),
            )
            draft = build_daywise_itinerary(plan_results, int(trip_days), int(attractions_per_day))
            if not draft:
                render_warning("No matching attractions were found. Try a different interest or increase the per-attraction budget.")
            else:
                render_success(f"Created a draft for {plan_city}, {plan_state}. Review the places and save the itinerary if it looks useful.")
                for day in draft:
                    with st.container(border=True):
                        day_date = trip_start_date + timedelta(days=int(day["day"]) - 1)
                        st.markdown(f"### Day {day['day']} · {day_date.strftime('%a, %d %b %Y')}")
                        day_cols = st.columns(min(3, len(day["attractions"])))
                        for col, place in zip(day_cols, day["attractions"]):
                            with col:
                                st.markdown(f"**{safe_text(place.get('attraction_name'))}**")
                                st.caption(f"{safe_text(place.get('attraction_type'))} · {safe_text(place.get('significance'))}")
                                st.caption(f"Entry fee: {format_price(place.get('entrance_fee_inr'))}")
                known_fees = []
                for planned_day in draft:
                    for planned_place in planned_day["attractions"]:
                        fee = pd.to_numeric(pd.Series([planned_place.get("entrance_fee_inr")]), errors="coerce").iloc[0]
                        if pd.notna(fee) and fee >= 0:
                            known_fees.append(float(fee))
                fee_per_person = sum(known_fees)
                cost1, cost2, cost3 = st.columns(3)
                cost1.metric("Known entry fees / person", format_price(fee_per_person))
                cost2.metric(f"Known fees for {int(traveller_count)} travellers", format_price(fee_per_person * int(traveller_count)))
                cost3.metric("Places in draft", sum(len(d["attractions"]) for d in draft))
                st.caption("Cost estimate includes only entry fees present in the historical attraction dataset. It excludes transport, meals, accommodation and unknown fees.")
                render_info("Planning draft only: the order is based on recommendation ranking, not geographic route optimisation. Check opening days, travel time and local conditions before travelling.")
                matching_hotels = hotels[hotels["City"].astype(str).str.casefold().eq(plan_city.casefold())].copy()
                if matching_hotels.empty:
                    matching_hotels = hotels[hotels["State"].astype(str).str.casefold().eq(plan_state.casefold())].copy()
                if not matching_hotels.empty:
                    st.markdown("#### Stay options to explore")
                    show = matching_hotels.sort_values("Rating_5_Scale", ascending=False, na_position="last").head(3)
                    stay_cols = st.columns(len(show))
                    for col, (_, hotel) in zip(stay_cols, show.iterrows()):
                        with col:
                            with st.container(border=True):
                                st.markdown(f"**{safe_text(hotel['Hotel_Name'])}**")
                                st.caption(f"{safe_text(hotel['City'])} · {safe_text(hotel['Property_Type'])}")
                                st.caption(f"Rating: {safe_text(hotel.get('Rating_5_Scale'))} · Price: {format_price(hotel.get('Price_Per_Night_INR'))}")
                matching_services = travel_services[travel_services["city"].astype(str).str.casefold().eq(plan_city.casefold())].head(3)
                if not matching_services.empty:
                    st.markdown("#### Tourism service providers listed for this city")
                    for _, provider in matching_services.iterrows():
                        st.caption(f"{safe_text(provider['provider_name'])} · {safe_text(provider['service_type'])} · historical 2019 directory record")
                itinerary_to_save = {"city": plan_city, "state": plan_state,
                                     "start_date": trip_start_date.isoformat(),
                                     "travellers": int(traveller_count), "days": draft}
                st.button("Save this itinerary", icon=":material/bookmark_add:", key="save_current_itinerary",
                          on_click=lambda value=itinerary_to_save: st.session_state.update({"saved_itinerary": value}))
        except ValueError as exc:
            render_warning(str(exc))
        except Exception as exc:
            render_error(f"Trip planning error: {exc}")
    else:
        render_info("Choose your destination and interests to create a day-wise draft. This is a transparent planning helper, not a route optimiser.")

# ----------------------------- HOTELS -----------------------------
elif active_page == "Hotels & Stays":
    render_page_hero(
        "STAYS FOR EVERY KIND OF JOURNEY", "Find a base for your next adventure.",
        "Explore hotel and accommodation listings across multiple Indian cities. Compare source ratings and property types; listed prices are historical snapshots, not live offers.",
        destination_photo_anchor("Udaipur", "Rajasthan", attractions), "hotels", "",
    )
    st.markdown('<div class="section-eyebrow">Find a place to stay</div>', unsafe_allow_html=True)
    st.header("Hotels & stays")
    st.caption("Browse historical listings from MakeMyTrip, Booking.com and Cleartrip source snapshots. These are not live offers or booking inventory.")
    price_count = int(pd.to_numeric(hotels["Price_Per_Night_INR"], errors="coerce").notna().sum())
    render_info(f"A nightly source price is present for {price_count:,} of {len(hotels):,} listings. Price filtering excludes records without a supplied price.")
    h1, h2, h3 = st.columns(3)
    with h1:
        h_state = st.selectbox("State", ["Any state"] + clean_options(hotels["State"]), key="hotel_state_v19")
    with h2:
        city_source = hotels if h_state == "Any state" else hotels[hotels["State"] == h_state]
        city_options = ["Any city"] + clean_options(city_source["City"])
        # If a previous state selection made the old city invalid, safely reset it.
        if st.session_state.get("hotel_city_v19") not in city_options:
            st.session_state["hotel_city_v19"] = "Any city"
        h_city = st.selectbox("City / destination", city_options, key="hotel_city_v19")
    with h3:
        h_sources = st.multiselect("Source platform", clean_options(hotels["Source_Platform"]),
                                   default=clean_options(hotels["Source_Platform"]), key="hotel_sources_v19")
    h4, h5, h6 = st.columns(3)
    with h4:
        h_search = st.text_input("Search hotel, locality or landmark", key="hotel_search_v19")
    with h5:
        # Show the numeric price field first, then its activation checkbox below it.
        st.session_state.setdefault("hotel_use_price_filter_v19", False)
        use_price = bool(st.session_state.get("hotel_use_price_filter_v19", False))
        max_price = st.number_input("Maximum price per night (₹)", min_value=0, max_value=200000,
                                    value=10000, step=500, disabled=not use_price, key="hotel_max_price_v19")
        use_price = st.checkbox("Apply maximum listed price", key="hotel_use_price_filter_v19")
    with h6:
        min_rating = st.select_slider("Minimum standardized rating", options=[0.0, 1.0, 2.0, 3.0, 3.5, 4.0, 4.5],
                                      value=0.0, key="hotel_min_rating_v19")

    filtered_h, hotel_filter_info = filter_hotel_listings(
        hotels, state=h_state, city=h_city, sources=h_sources, search=h_search,
        use_price=use_price, max_price=max_price, min_rating=min_rating,
    )

    # A destination may have hotel listings but no price in the source snapshot.
    if h_city != "Any city":
        hotel_city_photo = get_cached_commons_photo(destination_photo_anchor(h_city, h_state if h_state != "Any state" else "", attractions))
        hotel_photo_col, hotel_intro_col = st.columns([1, 1.7], gap="large", vertical_alignment="center")
        with hotel_photo_col:
            if not render_commons_photo(hotel_city_photo, mode="card", slot_key=f"hotel-city-{_photo_key(h_city)}"):
                st.markdown(visual_fallback_html(f"Stay in {h_city}", "Explore accommodation listings for this destination", "", "hotels"), unsafe_allow_html=True)
        with hotel_intro_col:
            st.markdown(f"### Find a stay in {html_escape(h_city)}")
            st.caption("The photograph represents the destination, not an individual property. Hotel listings do not include verified property photographs.")
            st.markdown("Compare source platforms, property categories and available historical ratings.")

    k1, k2, k3 = st.columns(3)
    k1.metric("Matching listings", f"{len(filtered_h):,}")
    k2.metric("Listings with a source price", f"{hotel_filter_info['priced_before_price_filter']:,}")
    k3.metric("Sources selected", f"{len(h_sources):,}")

    if filtered_h.empty:
        if use_price and hotel_filter_info["before_price_filter"] > 0 and hotel_filter_info["priced_before_price_filter"] == 0:
            render_warning(
                f"{hotel_filter_info['before_price_filter']:,} listing(s) match your destination and source filters, "
                "but none has a nightly price in the supplied historical data."
            )
            render_info(
                "Nightly prices are available only for the 580 MakeMyTrip records in this dataset. "
                "Booking.com and Cleartrip listings without a supplied price are hidden when the price filter is on."
            )
            st.button("Show matching listings without a price filter", icon=":material/filter_alt_off:", key="show_unpriced_hotel_matches",
                      on_click=disable_hotel_price_filter, type="primary", width="stretch")
        elif hotel_filter_info["before_price_filter"] > 0 and use_price:
            render_warning("Some listings matched your other filters, but none met the selected maximum price.")
            st.caption("Try increasing the maximum price or turning off the price filter.")
        else:
            render_info("No hotel listings match all the selected filters. Try another city, select more source platforms, or lower the minimum rating.")
    else:
        st.markdown('<div class="section-eyebrow">Places to stay</div>', unsafe_allow_html=True)
        st.caption("Showing up to 12 visual cards. Source ratings and prices are historical snapshots, not live offers.")
        card_rows = filtered_h.head(12)
        for start in range(0, len(card_rows), 3):
            cols = st.columns(3)
            for col, (_, hotel) in zip(cols, card_rows.iloc[start:start + 3].iterrows()):
                with col:
                    with st.container(border=True):
                        st.markdown(f"#### {html_escape(safe_text(hotel['Hotel_Name']))}")
                        st.caption(f"{safe_text(hotel['City'])}, {safe_text(hotel['State'])}")
                        st.markdown(f"**{html_escape(safe_text(hotel.get('Property_Type')))}** · {html_escape(safe_text(hotel.get('Star_Rating')))} star")
                        st.metric("Source rating", safe_text(hotel.get("Rating_5_Scale")),
                                  help=f"Original rating source: {safe_text(hotel.get('Rating_Source'))}")
                        st.markdown(f"**{format_price(hotel.get('Price_Per_Night_INR'))}** <span class='muted'>per night in source snapshot</span>", unsafe_allow_html=True)
                        st.caption(f"Source: {safe_text(hotel.get('Source_Platform'))}")
                        hotel_id = str(hotel["Hotel_ID"])
                        st.button("Save stay", icon=":material/favorite_border:", key=f"hotel_save_{hotel_id}", on_click=add_to_wishlist,
                                  args=("wishlist_hotels", hotel_id, {
                                      "id": hotel_id, "name": safe_text(hotel["Hotel_Name"]),
                                      "city": safe_text(hotel["City"]), "state": safe_text(hotel["State"]),
                                      "type": safe_text(hotel.get("Property_Type")),
                                      "price": safe_text(hotel.get("Price_Per_Night_INR")),
                                      "rating": safe_text(hotel.get("Rating_5_Scale")),
                                      "source": safe_text(hotel.get("Source_Platform")),
                                  }), width="stretch")
        if len(filtered_h) > 12:
            st.caption("The full matching set is available in the table and CSV download below.")
        display_cols = [c for c in ["Hotel_Name", "City", "State", "Locality", "Property_Type", "Star_Rating", "Rating_5_Scale", "Price_Per_Night_INR", "Source_Platform", "Potential_Duplicate_Flag"] if c in filtered_h.columns]
        with st.expander(f"View hotel listing table ({len(filtered_h):,} records)"):
            st.dataframe(filtered_h[display_cols].head(100), width="stretch", hide_index=True, height=320)
            if len(filtered_h) > 100:
                st.caption("Table limited to first 100 rows; CSV download contains all matches.")
        st.download_button("Download filtered hotel listings (CSV)", filtered_h.to_csv(index=False).encode("utf-8-sig"),
                           "filtered_hotels.csv", "text/csv", width="stretch")
    st.caption("Ratings come from different platforms and are not necessarily directly comparable. Duplicate flags are candidates for review, not confirmed duplicates.")

# ----------------------------- TRAVEL SERVICES -----------------------------
elif active_page == "Travel Services":
    render_page_hero(
        "LOCAL KNOW-HOW MAKES TRAVEL BETTER", "Connect with services along the way.",
        "Browse tour operators, travel agents and tourist transport providers from the supplied historical directory. Always verify contact details before use.",
        destination_photo_anchor("Darjeeling", "West Bengal", attractions), "services", "",
    )
    st.markdown('<div class="section-eyebrow">Find help for your journey</div>', unsafe_allow_html=True)
    st.header("Travel services & local operators")
    st.caption("Browse the historical directory of travel agents, tour operators and tourist transport providers.")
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
    if s_state != "Any state": filtered_s = filtered_s[filtered_s["state"] == s_state]
    if s_city != "Any city": filtered_s = filtered_s[filtered_s["city"] == s_city]
    if s_type != "All categories": filtered_s = filtered_s[filtered_s["service_type"] == s_type]
    if s_search.strip():
        q = s_search.strip().casefold()
        mask = filtered_s["provider_name"].fillna("").str.casefold().str.contains(q, regex=False) | filtered_s["address"].fillna("").str.casefold().str.contains(q, regex=False)
        filtered_s = filtered_s[mask]
    if s_city != "Any city":
        service_city_photo = get_cached_commons_photo(destination_photo_anchor(s_city, s_state if s_state != "Any state" else "", attractions))
        service_photo_col, service_intro_col = st.columns([1, 1.7], gap="large", vertical_alignment="center")
        with service_photo_col:
            if not render_commons_photo(service_city_photo, mode="card", slot_key=f"service-city-{_photo_key(s_city)}"):
                st.markdown(visual_fallback_html(f"Explore {s_city}", "Local operators and transport services", "", "services"), unsafe_allow_html=True)
        with service_intro_col:
            st.markdown(f"### Local services in {html_escape(s_city)}")
            st.caption("Explore the historical directory of operators and transport providers listed for this destination.")
    st.write(f"**{len(filtered_s):,}** matching provider records")
    if not filtered_s.empty:
        for start in range(0, min(len(filtered_s), 12), 3):
            cols = st.columns(3)
            for col, (_, provider) in zip(cols, filtered_s.iloc[start:start + 3].iterrows()):
                with col:
                    with st.container(border=True):
                        st.markdown(f"#### {safe_text(provider['provider_name'])}")
                        st.caption(safe_text(provider["service_type"]))
                        st.markdown(f"**{safe_text(provider['city'])}, {safe_text(provider['state'])}**")
                        st.caption(safe_text(provider.get("address")))
                        with st.expander("Contact details in source record"):
                            st.write(f"Phone: {safe_text(provider.get('phone'))}")
                            st.write(f"Email: {safe_text(provider.get('email'))}")
                            st.caption("Historical directory details from the 2019 reference extract; verify independently before contacting.")
    svc_cols = [c for c in ["provider_name", "service_type", "city", "state", "phone", "email", "address"] if c in filtered_s.columns]
    with st.expander(f"View directory table ({len(filtered_s):,} records)"):
        st.dataframe(filtered_s[svc_cols].head(100), width="stretch", hide_index=True, height=320)
        if len(filtered_s) > 100:
            st.caption("Table limited to first 100 rows; CSV download contains all matching records.")
    st.download_button("Download filtered providers (CSV)", filtered_s.to_csv(index=False).encode("utf-8-sig"), "filtered_travel_services.csv", width="stretch")
    render_warning("The source catalogue has a 2019 reference/update period. Provider operating status and contact details have not been independently verified.")

# ----------------------------- WISHLIST -----------------------------
elif active_page == "My Wishlist":
    render_page_hero(
        "YOUR JOURNEY, SAVED IN ONE PLACE", "Keep the places you do not want to forget.",
        "Collect destinations, accommodation options and draft itineraries into a personal travel board. Download your saved items before the session ends.",
        destination_photo_anchor("Udaipur", "Rajasthan", attractions), "wishlist", "",
    )
    st.markdown('<div class="section-eyebrow">Keep your favourites together</div>', unsafe_allow_html=True)
    st.header("My travel wishlist")
    st.caption("Saved items are kept in this Streamlit session only. Download them to keep a copy after the session ends.")
    saved_a = st.session_state.get("wishlist_attractions", {})
    saved_h = st.session_state.get("wishlist_hotels", {})
    saved_trip = st.session_state.get("saved_itinerary", [])
    w1, w2, w3 = st.columns(3)
    w1.metric("Saved attractions", len(saved_a))
    w2.metric("Saved stays", len(saved_h))
    w3.metric("Saved itinerary", "Yes" if saved_trip else "No")
    st.divider()
    st.subheader("Favourite attractions")
    if saved_a:
        saved_attraction_items = list(saved_a.items())[:6]
        saved_photo_queries = tuple(attraction_photo_query(item['name'], item['city'], item['state']) for _, item in saved_attraction_items)
        saved_photos = get_cached_commons_photos(saved_photo_queries) if saved_photo_queries else []
        for (key, item), saved_photo in zip(saved_attraction_items, saved_photos):
            with st.container(border=True):
                c1, c2 = st.columns([1, 3])
                with c1:
                    if not render_commons_photo(saved_photo, mode="card", slot_key=f"wishlist-{_photo_key(item['name'])}"):
                        st.markdown(visual_fallback_html(item['name'], f"{item['city']}, {item['state']}", "", "wishlist"), unsafe_allow_html=True)
                with c2:
                    st.markdown(f"**{html_escape(item['name'])}**")
                    st.caption(f"{item['city']}, {item['state']} · {item['type']} · Rating: {safe_text(item.get('rating'))}")
                    st.button("Remove from wishlist", icon=":material/delete_outline:", key=f"remove_attr_{key}", on_click=remove_from_wishlist, args=("wishlist_attractions", key))
        if len(saved_a) > 6:
            st.caption("Showing the first 6 saved attraction cards. Download the JSON export for your full wishlist.")
    else:
        render_info("No saved attractions yet. Use the Save place actions in Explore India or AI Discover.")
    st.subheader("Favourite stays")
    if saved_h:
        for key, item in list(saved_h.items()):
            with st.container(border=True):
                c1, c2 = st.columns([5, 1])
                with c1:
                    st.markdown(f"**{item['name']}**")
                    st.caption(f"{item['city']}, {item['state']} · {item['type']} · {item['source']} · Price: {item['price']}")
                with c2:
                    st.button("Remove", icon=":material/delete_outline:", key=f"remove_hotel_{key}", on_click=remove_from_wishlist, args=("wishlist_hotels", key))
    else:
        render_info("No saved hotels yet. Use Save stay in Hotels & Stays.")
    st.subheader("Saved itinerary")
    if saved_trip:
        st.markdown(f"**{saved_trip['city']}, {saved_trip['state']}**")
        if saved_trip.get("start_date"):
            st.caption(f"Start date: {saved_trip['start_date']} · Travellers: {saved_trip.get('travellers', 1)}")
        for day in saved_trip["days"]:
            names = [safe_text(p.get("attraction_name")) for p in day["attractions"]]
            st.markdown(f"- **Day {day['day']}:** " + " · ".join(names))
    else:
        render_info("You have not saved an itinerary yet. Create one in Plan My Trip.")
    export_payload = {
        "attractions": list(saved_a.values()), "hotels": list(saved_h.values()), "itinerary": saved_trip
    }
    st.download_button("Download my wishlist and itinerary (JSON)", pd.Series([export_payload]).to_json(orient="records", indent=2),
                       "my_tourism_wishlist.json", "application/json")

# ----------------------------- ABOUT -----------------------------
elif active_page == "About":
    render_page_hero(
        "BUILT TO BRING THE JOURNEY TOGETHER", "A discovery-first tourism companion.",
        "One student-built prototype connecting destination discovery, content-based recommendations, simple trip planning, hotel listings and tourism service directories.",
        destination_photo_anchor("Agra", "Uttar Pradesh", attractions), "about", "",
    )
    st.markdown('<div class="section-eyebrow">About this prototype</div>', unsafe_allow_html=True)
    st.header("An integrated starting point for Indian travel planning")
    st.markdown("""
    **Problem statement:** Tourists often need to search separate sources for attractions, accommodation and tourism-related services. This prototype brings these directories into one interface and adds content-based attraction recommendations and a draft itinerary helper.

    **Core capabilities:** destination discovery, TF-IDF + cosine-similarity attraction ranking, rule-based day-wise itinerary drafting, current model-based weather and five-day forecast, licence-filtered Wikimedia Commons destination photos, hotel browsing, provider directory search and a session-based wishlist.

    **Important limitations:** This is not a live booking marketplace. Hotel prices and service-provider records are historical source snapshots. There is no live room inventory, payment flow, verified provider status, route optimisation or live travel-time calculation. Wishlist data is session-only unless downloaded.
    """)
    st.subheader("Dataset transparency")
    st.markdown("""
    - Attractions: third-party curated destination dataset.
    - Hotels: MakeMyTrip, Booking.com and Cleartrip historical snapshots.
    - Travel services: Government of India open-data catalogue extract with a 2019 reference period.
    - Hotel ratings originate from different platforms and should not be treated as directly comparable.
    - Current weather and forecast: Open-Meteo geocoding and forecast APIs. Weather values are model-based; the app displays source attribution and the CC BY-NC 4.0 notice. See [Open-Meteo](https://open-meteo.com/).
    - Destination gallery: a 15-entry manually reviewed Wikimedia Commons image catalogue with dynamic Commons search as a fallback. Only public-domain/CC0 or CC BY/CC BY-SA images are displayed; creator, licence and source-file links are shown with each image. Validated image bytes are cached locally for repeat visits.
    - Check original dataset licences and attribution conditions before publishing or redistributing the underlying data. Open-Meteo's free API is intended for non-commercial use; arrange a suitable plan before commercial deployment.
    """)
    with st.expander("Photograph and live-data troubleshooting"):
        st.markdown(
            "Destination images are selected from a small, manually reviewed Commons catalogue first. "
            "A matching image is downloaded, validated and cached on this computer; the first visit to a "
            "new destination therefore needs an internet connection. If a previous network error was cached, "
            "you can clear the in-memory image lookup state and retry."
        )
        if st.button("Retry destination photographs", icon=":material/refresh:", key="retry_destination_photos_about", width="stretch"):
            clear_all_photo_caches()
            st.rerun()
        st.caption("Every displayed Commons image includes its creator, licence and source-file link. Unknown, NC and ND licences are not accepted.")

    st.subheader("Why the recommendations look the way they do")
    st.write("The app ranks attractions by text similarity between the selected tourist interests and the attraction text profiles. City, state, entry-fee and visit-time preferences act as transparent filters. Similarity is not predictive accuracy.")

st.markdown("<div class='site-footer'><strong>India Tourism Explorer</strong> <span>DISCOVER · PLAN · EXPERIENCE</span><br>Student ML prototype · Historical catalogue snapshots · No live bookings or confirmed availability</div>", unsafe_allow_html=True)

"""Visual design system for India Tourism Explorer.

A unified, vibrant Indian-travel identity: warm sandstone canvas, deep
emerald branding, saffron highlights, high-contrast surfaces and distinct
page accents. Streamlit layout remains responsible for responsive geometry;
CSS decorates bounded components rather than positioning content absolutely.
"""
from __future__ import annotations

BASE_CANVAS = {
    "bg_a": "#F0E9DC",
    "bg_b": "#FAF6EE",
    "surface": "#FFFEFA",
    "surface_2": "#F8F2E7",
    "ink": "#153C35",
    "muted": "#52685F",
    "border_base": "rgba(21,60,53,.14)",
}

PAGE_THEMES = {
    "Explore India": {
        **BASE_CANVAS, "accent": "#087F68", "accent_soft": "#E0F2E9",
        "border": "rgba(8,127,104,.25)", "glow": "rgba(8,127,104,.13)",
        "hero_a": "#064E46", "hero_b": "#07866F", "hero_c": "#E1A23C", "hero_variant": "explore",
    },
    "Destination Guide": {
        **BASE_CANVAS, "accent": "#B74B2F", "accent_soft": "#FBE8DC",
        "border": "rgba(201,88,54,.25)", "glow": "rgba(201,88,54,.12)",
        "hero_a": "#833C2C", "hero_b": "#CC623E", "hero_c": "#F0B34B", "hero_variant": "destination",
    },
    "AI Discover": {
        **BASE_CANVAS, "accent": "#5A4DC5", "accent_soft": "#ECEAFE",
        "border": "rgba(90,77,197,.24)", "glow": "rgba(90,77,197,.12)",
        "hero_a": "#34377D", "hero_b": "#6259C7", "hero_c": "#B06AA7", "hero_variant": "discover",
    },
    "Plan My Trip": {
        **BASE_CANVAS, "accent": "#B15320", "accent_soft": "#FCEBDD",
        "border": "rgba(201,106,37,.25)", "glow": "rgba(201,106,37,.12)",
        "hero_a": "#793A27", "hero_b": "#CC642F", "hero_c": "#F1B748", "hero_variant": "plan",
    },
    "Hotels & Stays": {
        **BASE_CANVAS, "accent": "#087F98", "accent_soft": "#E0F3F7",
        "border": "rgba(8,127,152,.23)", "glow": "rgba(8,127,152,.11)",
        "hero_a": "#10465D", "hero_b": "#087F98", "hero_c": "#53B9AB", "hero_variant": "hotels",
    },
    "Travel Services": {
        **BASE_CANVAS, "accent": "#5D7D2E", "accent_soft": "#EDF4E1",
        "border": "rgba(93,125,46,.24)", "glow": "rgba(93,125,46,.11)",
        "hero_a": "#345532", "hero_b": "#6B8E3D", "hero_c": "#D7AA4C", "hero_variant": "services",
    },
    "My Wishlist": {
        **BASE_CANVAS, "accent": "#A64076", "accent_soft": "#F8E6EF",
        "border": "rgba(166,64,118,.24)", "glow": "rgba(166,64,118,.11)",
        "hero_a": "#632B4D", "hero_b": "#A94777", "hero_c": "#E49AA0", "hero_variant": "wishlist",
    },
    "About": {
        **BASE_CANVAS, "accent": "#3C6F98", "accent_soft": "#E6F0F8",
        "border": "rgba(60,111,152,.24)", "glow": "rgba(60,111,152,.11)",
        "hero_a": "#28445F", "hero_b": "#4D789B", "hero_c": "#C39B62", "hero_variant": "about",
    },
}


def page_theme(page_name: str) -> dict[str, str]:
    """Return shared brand tokens and the selected page's accent palette."""
    return dict(PAGE_THEMES.get(page_name, PAGE_THEMES["Explore India"]))


def _relative_luminance(hex_colour: str) -> float:
    """Calculate WCAG relative luminance for a six-digit sRGB hex colour."""
    value = str(hex_colour).strip().lstrip("#")
    if len(value) != 6 or any(character not in "0123456789abcdefABCDEF" for character in value):
        raise ValueError(f"Expected a six-digit hex colour, got {hex_colour!r}")
    channels = [int(value[index:index + 2], 16) / 255 for index in (0, 2, 4)]
    linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    """Return the WCAG contrast ratio (1–21) for two opaque hex colours."""
    first = _relative_luminance(foreground)
    second = _relative_luminance(background)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def _dark_mode_css(theme: dict[str, str]) -> str:
    """Return a calm, layered dark palette with soft controls and readable text."""
    dark_accents = {
        "#087F68": "#79D9B8",
        "#B74B2F": "#FFAD91",
        "#5A4DC5": "#BDB4FF",
        "#B15320": "#FFC18D",
        "#087F98": "#86DCE7",
        "#5D7D2E": "#C7E39A",
        "#A64076": "#F2B1D0",
        "#3C6F98": "#A9D5F3",
    }
    accent = dark_accents.get(theme.get("accent", ""), "#79D9B8")
    return f"""
:root {{
  color-scheme: dark;
  --ite-canvas: #1B2521;
  --ite-canvas-2: #222F29;
  --ite-surface: #2C3A34;
  --ite-surface-2: #35473F;
  --ite-ink: #EAF0EC;
  --ite-muted: #BECCC3;
  --ite-accent: {accent};
  --ite-accent-soft: rgba(121,217,184,.13);
  --ite-border: rgba(197,220,207,.19);
}}
html, body, .stApp {{ color-scheme:dark !important; background:#1B2521 !important; color:#EAF0EC !important; }}
[data-testid="stAppViewContainer"] {{
  background:radial-gradient(ellipse at 96% 0%,rgba(112,157,132,.13),transparent 30%),
             linear-gradient(155deg,#1B2521 0%,#222F29 78%) !important;
  color:#EAF0EC !important;
}}
[data-testid="stMain"], [data-testid="stMarkdownContainer"] {{ color:#EAF0EC !important; }}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stWidgetLabel"] p, [data-testid="stCheckbox"] label,
[data-testid="stRadio"] label, [data-testid="stSelectbox"] label,
[data-testid="stTextInput"] label, [data-testid="stNumberInput"] label,
[data-testid="stDateInput"] label, [data-testid="stMultiSelect"] label,
[data-testid="stSlider"] label {{ color:#BECCC3 !important; -webkit-text-fill-color:#BECCC3 !important; opacity:1 !important; }}
h1,h2,h3,h4,h5,h6 {{ color:#EAF0EC !important; }}
.brandbar {{ background:rgba(44,58,52,.97) !important; border-color:rgba(197,220,207,.17) !important;
  box-shadow:0 8px 24px rgba(0,0,0,.16) !important; }}
.brandname {{ color:#EAF0EC !important; }}
.brandtag {{ color:{accent} !important; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#202D27,#1B2521) !important;
  border-right:1px solid rgba(197,220,207,.16) !important; }}
.sidebar-brand {{ padding:.55rem .5rem 1.15rem; margin-bottom:1rem; border-bottom:1px solid rgba(197,220,207,.16); }}
.sidebar-brandmark {{ width:42px; height:42px; display:grid; place-items:center; border-radius:13px;
  color:#F8F3E8; background:linear-gradient(140deg,#087F68,#D99C3A); margin-bottom:.72rem; }}
.sidebar-brandmark svg {{ width:24px; height:24px; }}
.sidebar-brandname {{ color:#EAF0EC !important; font-size:1rem; font-weight:900; letter-spacing:-.02em; }}
.sidebar-brandtag {{ color:#79D9B8 !important; font-size:.56rem; font-weight:900; letter-spacing:.16em; margin-top:.2rem; }}
.sidebar-nav-label {{ color:#AFC2B7 !important; font-size:.61rem; font-weight:900; letter-spacing:.17em; margin:.35rem .25rem .55rem; }}
.sidebar-footer {{ color:#9FB2A7 !important; font-size:.72rem; line-height:1.5; border-top:1px solid rgba(197,220,207,.14); margin-top:1rem; padding:.9rem .35rem; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button {{ justify-content:flex-start !important; text-align:left !important;
  min-height:2.75rem !important; border-radius:12px !important; margin:.12rem 0 !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] {{ background:#2C3A34 !important;
  color:#EAF0EC !important; border-color:rgba(197,220,207,.16) !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] * {{ color:#EAF0EC !important; -webkit-text-fill-color:#EAF0EC !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"]:hover {{ background:#35473F !important; border-color:#79D9B8 !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] {{ background:#0B705E !important; color:#FFFFFF !important;
  border-color:#79D9B8 !important; box-shadow:0 5px 14px rgba(0,0,0,.18) !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] * {{ color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; }}
.st-key-ite_toggle_appearance {{ display:flex !important; justify-content:flex-end !important; }}
.st-key-ite_toggle_appearance button {{ width:2.8rem !important; min-width:2.8rem !important; height:2.8rem !important;
  min-height:2.8rem !important; padding:0 !important; border-radius:50% !important; background:#2C3A34 !important;
  color:#EAF0EC !important; border:1px solid rgba(197,220,207,.25) !important; }}
.st-key-ite_toggle_appearance button:hover {{ background:#35473F !important; border-color:{accent} !important; }}

/* Bordered Streamlit containers and app-owned cards get a gentle lift from the canvas. */
[data-testid="stVerticalBlockBorderWrapper"] > div {{ background:#2C3A34 !important;
  border-color:rgba(197,220,207,.18) !important; box-shadow:0 6px 18px rgba(0,0,0,.12) !important; }}
.trip-day-card, .hotel-listing-card, .destination-grid-card {{ background:#2C3A34 !important;
  color:#EAF0EC !important; border-color:rgba(197,220,207,.20) !important; box-shadow:0 7px 19px rgba(0,0,0,.14) !important; }}
.destination-grid-card__title, .destination-card-title, .hotel-listing-card h4,
.destination-section, .flow-title {{ color:#EAF0EC !important; }}
.destination-count {{ color:#BECCC3 !important; background:#35473F !important; }}
.destination-count strong {{ color:{accent} !important; }}
.section-band {{ color:#E6EEE9 !important; background:rgba(121,217,184,.10) !important; }}
.attraction-facts span, .provider-type-pill {{ background:#35473F !important; color:#E0EAE4 !important;
  border-color:rgba(197,220,207,.20) !important; }}
[data-testid="stMetric"] {{ background:linear-gradient(145deg,#35463F,#2C3A34) !important;
  border-color:rgba(197,220,207,.20) !important; }}
[data-testid="stMetricLabel"] p {{ color:#BECCC3 !important; }}
[data-testid="stMetricValue"] {{ color:#EAF0EC !important; }}
[data-testid="stMetricDelta"] {{ color:{accent} !important; }}

/* All input controls use a soft forest-slate surface instead of glaring white. */
div[data-baseweb="select"], div[data-baseweb="select"] > div,
div[data-baseweb="select"] [role="combobox"], div[data-baseweb="input"],
div[data-baseweb="input"] > div, [data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input, [data-testid="stDateInput"] input,
[data-testid="stTextArea"] textarea, [data-testid="stTextArea"] textarea,
[data-testid="stFileUploader"] section {{
  background:#35473F !important; color:#EAF0EC !important; -webkit-text-fill-color:#EAF0EC !important;
  border-color:rgba(197,220,207,.28) !important;
}}
div[data-baseweb="select"] *, div[data-baseweb="input"] *,
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input, [data-testid="stTextArea"] textarea {{
  color:#EAF0EC !important; -webkit-text-fill-color:#EAF0EC !important;
}}
[data-testid="stTextInput"] input::placeholder, [data-testid="stTextArea"] textarea::placeholder {{
  color:#B8C8BE !important; -webkit-text-fill-color:#B8C8BE !important; opacity:1 !important;
}}
[data-testid="stNumberInput"] button, [data-testid="stDateInput"] button {{
  background:#40564B !important; color:#EAF0EC !important; border-color:rgba(197,220,207,.24) !important;
}}
[data-testid="stNumberInput"] input:disabled {{ background:#2B3933 !important; color:#B8C8BE !important;
  -webkit-text-fill-color:#B8C8BE !important; opacity:1 !important; }}
[data-testid="stMultiSelect"] [data-baseweb="tag"] {{ background:#456255 !important; color:#F0F5F1 !important; }}
[data-testid="stMultiSelect"] [data-baseweb="tag"] *, [data-testid="stMultiSelect"] [data-baseweb="tag"] span {{
  color:#F0F5F1 !important; -webkit-text-fill-color:#F0F5F1 !important;
}}
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p,
[data-testid="stRadio"] label, [data-testid="stRadio"] label p {{ color:#D8E3DC !important;
  -webkit-text-fill-color:#D8E3DC !important; }}
[data-testid="stCheckbox"] input, [data-testid="stRadio"] input {{ accent-color:{accent} !important; }}
[data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {{ background:{accent} !important; }}
[data-testid="stSlider"] [data-baseweb="slider"] [data-testid="stTickBar"] {{ background:#50645A !important; }}

/* Buttons, including disabled action buttons, must not stay white in dark mode. */
div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button,
div[data-testid="stFormSubmitButton"] button, [data-testid="stBaseButton-secondary"] {{
  background:#35473F !important; color:#EAF0EC !important; -webkit-text-fill-color:#EAF0EC !important;
  border:1px solid rgba(197,220,207,.22) !important; box-shadow:0 3px 10px rgba(0,0,0,.12) !important;
}}
div[data-testid="stButton"] button *, div[data-testid="stDownloadButton"] button *,
div[data-testid="stFormSubmitButton"] button *, [data-testid="stBaseButton-secondary"] * {{
  color:#EAF0EC !important; -webkit-text-fill-color:#EAF0EC !important;
}}
div[data-testid="stButton"] button:hover, div[data-testid="stDownloadButton"] button:hover,
[data-testid="stBaseButton-secondary"]:hover {{ background:#40564B !important; border-color:{accent} !important; }}
div[data-testid="stButton"] button:disabled, div[data-testid="stButton"] button[disabled],
div[data-testid="stButton"] button[aria-disabled="true"],
div[data-testid="stDownloadButton"] button:disabled,
div[data-testid="stFormSubmitButton"] button:disabled {{
  background:#2B3933 !important; color:#B8C8BE !important; -webkit-text-fill-color:#B8C8BE !important;
  border-color:rgba(197,220,207,.14) !important; opacity:1 !important; box-shadow:none !important;
}}
div[data-testid="stButton"] button:disabled *, div[data-testid="stButton"] button[disabled] *,
div[data-testid="stButton"] button[aria-disabled="true"] * {{ color:#B8C8BE !important; -webkit-text-fill-color:#B8C8BE !important; }}
div[data-testid="stButton"] button[kind="primary"], div[data-testid="stFormSubmitButton"] button[kind="primary"],
[data-testid="stBaseButton-primary"] {{ background:#0B705E !important; color:#FFFFFF !important;
  -webkit-text-fill-color:#FFFFFF !important; border-color:#0B705E !important; }}
div[data-testid="stButton"] button[kind="primary"] *, [data-testid="stBaseButton-primary"] * {{
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;
}}

/* App-owned circular Light/Dark toggle and popovers. */
[data-baseweb="popover"] > div, [role="listbox"], [data-baseweb="menu"] {{
  background:#2C3A34 !important; color:#EAF0EC !important; border-color:rgba(197,220,207,.20) !important;
}}
[role="option"], [data-baseweb="menu"] [role="menuitem"] {{ color:#EAF0EC !important; }}
[role="option"]:hover, [data-baseweb="menu"] [role="menuitem"]:hover {{ background:#40564B !important; }}

/* Muted status banners with readable text; no saturated alert blocks. */
.ite-notice {{ background:#30483D !important; border-color:#557465 !important; color:#E5F0E9 !important;
  -webkit-text-fill-color:#E5F0E9 !important; }}
.ite-notice--info {{ background:#2F4350 !important; border-color:#526F80 !important; color:#E1EDF3 !important; -webkit-text-fill-color:#E1EDF3 !important; }}
.ite-notice--success {{ background:#30483A !important; border-color:#5A7A61 !important; color:#E2F0E4 !important; -webkit-text-fill-color:#E2F0E4 !important; }}
.ite-notice--warning {{ background:#4A402E !important; border-color:#806E4C !important; color:#F6EBD2 !important; -webkit-text-fill-color:#F6EBD2 !important; }}
.ite-notice--error {{ background:#493437 !important; border-color:#80585F !important; color:#F7E6E8 !important; -webkit-text-fill-color:#F7E6E8 !important; }}
[data-testid*="stAlert"], [class*="stAlert"], [role="alert"] {{ background:#30483D !important;
  border-color:#557465 !important; color:#E5F0E9 !important; -webkit-text-fill-color:#E5F0E9 !important; }}
[data-testid*="stAlert"] *, [class*="stAlert"] *, [role="alert"] *,
[data-testid*="stAlert"] p, [data-testid*="stAlert"] span {{ color:#E5F0E9 !important; -webkit-text-fill-color:#E5F0E9 !important; }}

[data-testid="stDataFrame"] {{ background:#2C3A34 !important; border-color:rgba(197,220,207,.18) !important; }}
[data-testid="stDataFrame"] [data-testid="glideDataEditor"] {{ background:#2C3A34 !important; color:#EAF0EC !important; }}
[data-testid="stDataFrame"] canvas {{ color-scheme:dark !important; }}
[data-testid="stExpander"] {{ background:#2C3A34 !important; border-color:rgba(197,220,207,.20) !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] details {{ color:#EAF0EC !important; }}
[data-testid="stDialog"] [data-testid="stDialogContent"] {{ background:#2C3A34 !important; color:#EAF0EC !important; }}
.ite-lightbox {{ background:#0D1512 !important; }}
.photo-credit, .small-note, .muted, .site-footer {{ color:#BECCC3 !important; }}
.photo-credit a, [data-testid="stMarkdownContainer"] a {{ color:{accent} !important; }}
.destination-section .line {{ background:rgba(197,220,207,.20) !important; }}
hr {{ border-color:rgba(197,220,207,.18) !important; }}
"""



_NAV_HEADER_POLISH_CSS = r"""
/* Editorial masthead: calm typography, one clear mark, no oversized gradient card. */
.site-masthead {
  display:flex !important; align-items:center !important; gap:1rem !important;
  min-height:68px; padding:.35rem 0 .82rem !important; margin:.05rem 0 0 !important;
  background:transparent !important; border:0 !important; border-bottom:1px solid var(--ite-border) !important;
  border-radius:0 !important; box-shadow:none !important;
}
.site-masthead__mark {
  display:grid; place-items:center; flex:0 0 44px; width:44px; height:44px;
  border-radius:13px; background:#0B6657 !important;
  border:1px solid rgba(232,199,123,.48); box-shadow:0 3px 9px rgba(15,55,45,.12);
}
.site-masthead__mark svg { width:29px; height:29px; display:block; }
.site-masthead__copy { display:flex; flex-direction:column; justify-content:center; gap:.14rem; min-width:0; }
.site-masthead__eyebrow { color:var(--ite-accent) !important; font-size:.59rem; line-height:1.15;
  letter-spacing:.17em; font-weight:850; text-transform:uppercase; }
.site-masthead__title { color:var(--ite-ink) !important; font-size:1.38rem; line-height:1.15;
  font-weight:820; letter-spacing:-.035em; }
.site-masthead__side-note { margin-left:auto; padding-left:1.15rem; border-left:1px solid var(--ite-border);
  color:var(--ite-muted) !important; font-size:.78rem; font-weight:600; white-space:nowrap; }
.site-status-line { color:var(--ite-muted) !important; font-size:.76rem; line-height:1.45;
  margin:.42rem 0 1.35rem; }

/* A compact, editorial sidebar intro avoids repeating the full brand header. */
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,var(--ite-surface-2),var(--ite-canvas)) !important;
  border-right:1px solid var(--ite-border) !important;
}
.sidebar-brand { padding:.55rem .25rem 1rem !important; margin-bottom:.85rem !important;
  border-bottom:1px solid var(--ite-border) !important; }
.sidebar-brand-kicker { color:var(--ite-accent) !important; font-size:.61rem; font-weight:850;
  letter-spacing:.16em; line-height:1.2; text-transform:uppercase; }
.sidebar-brandname { color:var(--ite-ink) !important; font-size:1.2rem; line-height:1.2;
  font-weight:820; letter-spacing:-.035em; margin-top:.34rem; }
.sidebar-brandtag { color:var(--ite-muted) !important; font-size:.70rem; line-height:1.35;
  font-weight:550; margin-top:.25rem; letter-spacing:0; }
.sidebar-nav-label { color:var(--ite-muted) !important; font-size:.61rem; font-weight:850;
  letter-spacing:.16em; margin:.38rem .25rem .62rem; }
.sidebar-footer { color:var(--ite-muted) !important; font-size:.65rem; font-weight:750;
  letter-spacing:.12em; line-height:1.5; border-top:1px solid var(--ite-border);
  margin-top:1rem; padding:.85rem .25rem; }

/* Sidebar navigation: fixed icon column and consistently left-aligned labels. */
[data-testid="stSidebar"] [class*="st-key-navigation_"] { width:100%; }
[data-testid="stSidebar"] [class*="st-key-navigation_"] button {
  display:flex !important; align-items:center !important; justify-content:flex-start !important;
  width:100% !important; min-height:3.05rem !important; padding:.65rem .82rem !important;
  margin:.14rem 0 !important; border-radius:12px !important; text-align:left !important;
  font-size:.91rem !important; font-weight:680 !important; line-height:1.2 !important;
  box-shadow:none !important; transform:none; transition:background .16s ease,border-color .16s ease,box-shadow .16s ease !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button > div {
  display:flex !important; flex-direction:row !important; align-items:center !important;
  justify-content:flex-start !important; gap:.72rem !important; width:100% !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button [data-testid="stIconMaterial"] {
  display:inline-flex !important; flex:0 0 1.45rem !important; width:1.45rem !important;
  min-width:1.45rem !important; align-items:center !important; justify-content:center !important;
  font-size:1.32rem !important; line-height:1 !important; opacity:1 !important;
  font-variation-settings:'FILL' 1,'wght' 650,'GRAD' 0,'opsz' 24 !important;
  color:var(--ite-accent) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [class*="st-key-navigation_"] button [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [class*="st-key-navigation_"] button p,
[data-testid="stSidebar"] [class*="st-key-navigation_"] button [data-testid="stIconMaterial"] + * {
  flex:1 1 auto !important; width:100% !important; margin:0 !important;
  text-align:left !important; line-height:1.25 !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] {
  background:var(--ite-surface) !important; color:var(--ite-ink) !important;
  -webkit-text-fill-color:var(--ite-ink) !important; border:1px solid var(--ite-border) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"]:hover {
  background:var(--ite-accent-soft) !important; border-color:var(--ite-accent) !important;
  box-shadow:0 4px 11px rgba(20,50,40,.07) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] * {
  opacity:1 !important; color:var(--ite-ink) !important; -webkit-text-fill-color:var(--ite-ink) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] [data-testid="stIconMaterial"] {
  color:var(--ite-accent) !important; -webkit-text-fill-color:var(--ite-accent) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] {
  background:#075B4F !important; color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;
  border:1px solid #075B4F !important; box-shadow:0 5px 13px rgba(7,91,79,.17) !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] *,
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] [data-testid="stIconMaterial"] {
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; opacity:1 !important;
  font-weight:800 !important;
}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button:focus-visible {
  outline:3px solid #D99A36 !important; outline-offset:2px !important;
}

/* The theme control is centered in its own header column and in the circular button. */
.st-key-ite_toggle_appearance {
  display:flex !important; align-items:center !important; justify-content:center !important;
  width:100% !important; min-height:68px !important; height:100% !important; margin:0 !important;
}
.st-key-ite_toggle_appearance > div {
  display:flex !important; align-items:center !important; justify-content:center !important;
  width:100% !important;
}
.st-key-ite_toggle_appearance button {
  display:flex !important; align-items:center !important; justify-content:center !important;
  margin:0 auto !important; width:46px !important; min-width:46px !important;
  height:46px !important; min-height:46px !important; padding:0 !important;
  border-radius:50% !important; background:var(--ite-surface) !important;
  color:var(--ite-accent) !important; -webkit-text-fill-color:var(--ite-accent) !important;
  border:1px solid var(--ite-border) !important; box-shadow:0 3px 10px rgba(20,50,40,.08) !important;
}
.st-key-ite_toggle_appearance button > div {
  display:flex !important; align-items:center !important; justify-content:center !important;
  width:100% !important; gap:0 !important;
}
.st-key-ite_toggle_appearance button [data-testid="stIconMaterial"] {
  display:inline-flex !important; align-items:center !important; justify-content:center !important;
  font-size:1.42rem !important; line-height:1 !important; margin:0 !important; opacity:1 !important;
  font-variation-settings:'FILL' 1,'wght' 650,'GRAD' 0,'opsz' 24 !important;
  color:var(--ite-accent) !important; -webkit-text-fill-color:var(--ite-accent) !important;
}
.st-key-ite_toggle_appearance button:hover {
  background:var(--ite-accent-soft) !important; border-color:var(--ite-accent) !important;
}
@media(max-width:900px) {
  .site-masthead__side-note { display:none !important; }
}
@media(max-width:640px) {
  .site-masthead { min-height:58px; gap:.68rem !important; padding:.25rem 0 .7rem !important; }
  .site-masthead__mark { flex-basis:39px; width:39px; height:39px; border-radius:11px; }
  .site-masthead__mark svg { width:25px; height:25px; }
  .site-masthead__title { font-size:1.08rem; }
  .site-masthead__eyebrow { font-size:.53rem; }
  .st-key-ite_toggle_appearance { min-height:58px !important; }
  .st-key-ite_toggle_appearance button { width:42px !important; min-width:42px !important; height:42px !important; min-height:42px !important; }
  [data-testid="stSidebar"] [class*="st-key-navigation_"] button { min-height:2.85rem !important; }
}
"""

def page_css(theme: dict[str, str], appearance_mode: str = "Light") -> str:
    """Build light, dark, or OS-following CSS for the app-owned design system."""
    css = f"""
:root {{
  color-scheme: light;
  --ite-canvas: {theme['bg_a']};
  --ite-canvas-2: {theme['bg_b']};
  --ite-surface: {theme['surface']};
  --ite-surface-2: {theme['surface_2']};
  --ite-ink: {theme['ink']};
  --ite-muted: {theme['muted']};
  --ite-accent: {theme['accent']};
  --ite-accent-soft: {theme['accent_soft']};
  --ite-border: {theme['border']};
}}
*, *::before, *::after {{ box-sizing:border-box; }}
html, body, .stApp {{ font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  background:var(--ite-canvas) !important; color:var(--ite-ink) !important; overflow-x:hidden; }}
[data-testid="stAppViewContainer"] {{
  background:
    radial-gradient(ellipse at 96% 0%, {theme['glow']}, transparent 28%),
    linear-gradient(155deg,var(--ite-canvas) 0%,var(--ite-canvas-2) 76%) !important;
  color:var(--ite-ink) !important;
}}
[data-testid="stMain"], [data-testid="stMarkdownContainer"] {{ color:var(--ite-ink) !important; min-width:0; }}
[data-testid="stHeader"] {{ background:transparent !important; }}
[data-testid="stMain"] .block-container {{ max-width:1360px !important; padding:1.1rem 2rem 4rem !important; }}
[data-testid="stHorizontalBlock"], [data-testid="column"], [data-testid="stVerticalBlock"] {{ min-width:0 !important; }}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"], [data-testid="stWidgetLabel"] p,
[data-testid="stCheckbox"] label, [data-testid="stRadio"] label,
[data-testid="stSelectbox"] label, [data-testid="stTextInput"] label,
[data-testid="stNumberInput"] label, [data-testid="stDateInput"] label,
[data-testid="stMultiSelect"] label, [data-testid="stSlider"] label {{
  color:var(--ite-muted) !important; -webkit-text-fill-color:var(--ite-muted) !important; opacity:1 !important;
}}
[data-testid="stCaptionContainer"] p {{ color:#52685F !important; -webkit-text-fill-color:#52685F !important; opacity:1 !important; }}
h1,h2,h3,h4,h5,h6 {{ color:var(--ite-ink) !important; letter-spacing:-.034em; }}
h1 {{ font-weight:900 !important; }}

/* Brand header */
.brandbar {{ display:flex; align-items:center; gap:.9rem; background:rgba(255,254,250,.96);
  border:1px solid rgba(21,60,53,.12); border-radius:18px; padding:.72rem 1.05rem;
  margin:.08rem 0 .35rem; box-shadow:0 8px 24px rgba(39,52,43,.075); }}
.brandmark {{ width:46px; height:46px; display:grid; place-items:center; border-radius:14px;
  background:linear-gradient(140deg,#087F68,#E9A43B) !important;
  box-shadow:0 5px 14px rgba(8,127,104,.20); }}
.brandmark svg {{ width:25px; height:25px; }}
.brandname {{ color:#153C35 !important; font-size:1.1rem; line-height:1.15; font-weight:900; letter-spacing:-.025em; }}
.brandtag {{ color:#087F68 !important; font-size:.59rem; letter-spacing:.19em; font-weight:900; margin-top:.22rem; }}
.live-kicker,.section-eyebrow {{ color:var(--ite-accent) !important; font-size:.66rem; font-weight:900;
  letter-spacing:.17em; text-transform:uppercase; margin:.6rem 0 .42rem; }}

/* Persistent left-side navigation with clear active and hover states. */
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#F8F4EA,#F0E9DC) !important;
  border-right:1px solid rgba(21,60,53,.12) !important; }}
.sidebar-brand {{ padding:.55rem .5rem 1.15rem; margin-bottom:1rem; border-bottom:1px solid rgba(21,60,53,.13); }}
.sidebar-brandmark {{ width:42px; height:42px; display:grid; place-items:center; border-radius:13px;
  color:#F8F3E8; background:linear-gradient(140deg,#087F68,#D99C3A); margin-bottom:.72rem; }}
.sidebar-brandmark svg {{ width:24px; height:24px; }}
.sidebar-brandname {{ color:#153C35 !important; font-size:1rem; font-weight:900; letter-spacing:-.02em; }}
.sidebar-brandtag {{ color:#087F68 !important; font-size:.56rem; font-weight:900; letter-spacing:.16em; margin-top:.2rem; }}
.sidebar-nav-label {{ color:#6C7D73 !important; font-size:.61rem; font-weight:900; letter-spacing:.17em; margin:.35rem .25rem .55rem; }}
.sidebar-footer {{ color:#687A72 !important; font-size:.72rem; line-height:1.5; border-top:1px solid rgba(21,60,53,.12); margin-top:1rem; padding:.9rem .35rem; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button {{ justify-content:flex-start !important; text-align:left !important;
  min-height:2.75rem !important; border-radius:12px !important; margin:.12rem 0 !important; font-weight:750 !important;
  box-shadow:0 2px 7px rgba(35,50,42,.035) !important; transition:background .16s ease,border-color .16s ease,transform .16s ease !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] {{ background:#FFFEFA !important;
  color:#24483F !important; border:1px solid rgba(21,60,53,.17) !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"] * {{ color:#24483F !important; -webkit-text-fill-color:#24483F !important; opacity:1 !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="secondary"]:hover {{ background:var(--ite-accent-soft) !important;
  color:var(--ite-accent) !important; border-color:var(--ite-accent) !important; transform:translateY(-1px); }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] {{ background:#075B4F !important;
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; border:2px solid #075B4F !important;
  box-shadow:0 6px 15px rgba(7,91,79,.18) !important; outline:2px solid #FFFFFF !important; outline-offset:-4px !important; }}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button[kind="primary"] * {{
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; opacity:1 !important; font-weight:900 !important;
}}
[data-testid="stSidebar"] [class*="st-key-navigation_"] button:focus-visible {{ outline:3px solid #E0A13B !important; outline-offset:3px !important; }}
.st-key-ite_toggle_appearance {{ display:flex !important; justify-content:flex-end !important; }}
.st-key-ite_toggle_appearance button {{ width:2.8rem !important; min-width:2.8rem !important; height:2.8rem !important;
  min-height:2.8rem !important; padding:0 !important; border-radius:50% !important; background:#FFFEFA !important;
  color:#24483F !important; border:1px solid rgba(21,60,53,.20) !important; box-shadow:0 3px 10px rgba(35,50,42,.07) !important; }}
.st-key-ite_toggle_appearance button:hover {{ background:var(--ite-accent-soft) !important; border-color:var(--ite-accent) !important; }}

/* Surfaces, cards and metrics */
[data-testid="stVerticalBlockBorderWrapper"] > div {{ background:var(--ite-surface) !important;
  border:1px solid rgba(21,60,53,.12) !important; border-radius:18px !important;
  box-shadow:0 7px 21px rgba(48,57,44,.055) !important; min-width:0; }}
[data-testid="stMetric"] {{ background:linear-gradient(145deg,#FFFEFA,#F8F1E4) !important;
  border:1px solid var(--ite-border) !important; border-radius:15px !important; padding:.76rem .88rem !important; }}
[data-testid="stMetricLabel"] p {{ color:#60766D !important; font-weight:750; }}
[data-testid="stMetricValue"] {{ color:var(--ite-ink) !important; font-weight:900; }}
[data-testid="stMetricDelta"] {{ color:var(--ite-accent) !important; }}

/* Controls: readable labels, values, placeholders and disabled states. */
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div,
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input, [data-testid="stTextArea"] textarea {{
  background:#FFFEFA !important; color:#183F37 !important; -webkit-text-fill-color:#183F37 !important;
  border:1px solid rgba(21,60,53,.24) !important; border-radius:11px !important; min-height:2.72rem;
}}
[data-testid="stTextInput"] input::placeholder, [data-testid="stTextArea"] textarea::placeholder {{
  color:#687A72 !important; -webkit-text-fill-color:#687A72 !important; opacity:1 !important;
}}
[data-testid="stNumberInput"] input:disabled {{ background:#EEEAE1 !important; color:#596B63 !important;
  -webkit-text-fill-color:#596B63 !important; opacity:1 !important; }}
[data-testid="stMultiSelect"] [data-baseweb="tag"] {{ background:var(--ite-accent-soft) !important;
  color:var(--ite-ink) !important; border:1px solid var(--ite-border) !important; }}
[data-testid="stMultiSelect"] [data-baseweb="tag"] *, [data-testid="stMultiSelect"] [data-baseweb="tag"] span {{
  color:#183F37 !important; -webkit-text-fill-color:#183F37 !important; opacity:1 !important;
}}
[data-testid="stSlider"] [role="slider"] {{ background:var(--ite-accent) !important; }}
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p {{ color:#294D42 !important; -webkit-text-fill-color:#294D42 !important; opacity:1 !important; }}
[data-testid="stCheckbox"] input:focus-visible + div {{ outline:3px solid #D18B26 !important; outline-offset:2px !important; }}

/* Buttons */
div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button,
div[data-testid="stFormSubmitButton"] button {{ border-radius:12px !important; min-height:2.55rem; font-weight:800;
  background:#FFFEFA !important; color:#21483F !important; border:1px solid rgba(21,60,53,.16) !important;
  box-shadow:0 4px 12px rgba(35,52,43,.05); transition:transform .16s ease,box-shadow .16s ease,border-color .16s ease; }}
div[data-testid="stButton"] button:hover, div[data-testid="stDownloadButton"] button:hover {{ transform:translateY(-1px);
  color:var(--ite-accent) !important; border-color:var(--ite-accent) !important; box-shadow:0 8px 18px var(--ite-accent-soft); }}
div[data-testid="stButton"] button[kind="primary"], div[data-testid="stFormSubmitButton"] button[kind="primary"],
div[data-testid="stButton"] [data-testid="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"] {{
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; background:#075B4F !important;
  border:1px solid #075B4F !important; box-shadow:0 8px 18px rgba(7,91,79,.18) !important; }}
div[data-testid="stButton"] button[kind="primary"] *,
div[data-testid="stFormSubmitButton"] button[kind="primary"] *,
div[data-testid="stButton"] [data-testid="stBaseButton-primary"] *,
div[data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"] * {{
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; opacity:1 !important; }}

/* Status messages use app-owned light surfaces so they stay readable even if
   Streamlit changes its internal alert DOM between releases. */
.ite-notice {{ display:block; width:100%; padding:.82rem 1rem; margin:.38rem 0 .82rem;
  border-radius:13px; border:1px solid #B8D3C5; background:#EAF3EF !important;
  color:#173C35 !important; -webkit-text-fill-color:#173C35 !important;
  font-size:.91rem; line-height:1.55; font-weight:600; overflow-wrap:anywhere;
  box-shadow:0 4px 12px rgba(21,60,53,.035); }}
.ite-notice * {{ color:inherit !important; -webkit-text-fill-color:currentColor !important;
  background:transparent !important; opacity:1 !important; }}
.ite-notice--info {{ background:#EAF2F8 !important; border-color:#B7CCDD !important;
  color:#183F57 !important; -webkit-text-fill-color:#183F57 !important; }}
.ite-notice--success {{ background:#E9F4EB !important; border-color:#A9CEAF !important;
  color:#174B2C !important; -webkit-text-fill-color:#174B2C !important; }}
.ite-notice--warning {{ background:#FFF3DA !important; border-color:#E8CB8B !important;
  color:#654500 !important; -webkit-text-fill-color:#654500 !important; }}
.ite-notice--error {{ background:#FCECEC !important; border-color:#E5B2B2 !important;
  color:#702626 !important; -webkit-text-fill-color:#702626 !important; }}
/* Compatibility guard for native Streamlit alerts in third-party widgets. Match
   both test IDs and generated class names rather than one brittle DOM selector. */
[data-testid*="stAlert"], [class*="stAlert"], [role="alert"] {{
  border-radius:14px !important; border:1px solid #B8D3C5 !important;
  background:#EAF3EF !important; color:#173C35 !important;
  -webkit-text-fill-color:#173C35 !important; opacity:1 !important;
}}
[data-testid*="stAlert"] *, [class*="stAlert"] *, [role="alert"] *,
[data-testid*="stAlert"] p, [data-testid*="stAlert"] span {{
  color:#173C35 !important; -webkit-text-fill-color:#173C35 !important; opacity:1 !important;
}}
[data-testid*="stAlert"] svg, [class*="stAlert"] svg {{ color:#17634F !important; fill:currentColor !important; opacity:1 !important; }}
[data-testid="stDataFrame"] {{ border:1px solid rgba(21,60,53,.13); border-radius:14px; overflow:hidden; background:#FFFEFA; }}
[data-testid="stMarkdownContainer"] a {{ color:var(--ite-accent) !important; font-weight:800; }}
[data-testid="stMarkdownContainer"] a:hover {{ color:#9B4A2F !important; text-decoration-thickness:2px; }}
/* Photo previews use a consistent 3:2 frame without cropping the original.
   The previous fixed-height + object-fit:cover rule leaked into Streamlit's
   expanded image overlay and cut off the top/bottom of full-size photographs. */
[class*="st-key-ite-photo-"] [data-testid="stImage"] {{ width:100%; overflow:visible !important; border-radius:15px; background:transparent; }}
[class*="st-key-ite-photo-hero-"] [data-testid="stImage"] img,
[class*="st-key-ite-photo-card-"] [data-testid="stImage"] img,
[class*="st-key-ite-photo-gallery-"] [data-testid="stImage"] img {{ display:block; width:100% !important; height:auto !important;
  aspect-ratio:3 / 2; max-height:78vh; border-radius:15px; object-fit:contain !important;
  background:rgba(21,60,53,.035); transition:filter .18s ease; }}
[class*="st-key-ite-photo-gallery-"] [data-testid="stImage"] img {{ border-radius:12px; }}
[class*="st-key-ite-photo-"] [data-testid="stImage"] img:hover {{ filter:saturate(1.04) contrast(1.01); }}
/* Streamlit's native expanded-image overlay must always fit the entire source.
   These rules override the thumbnail frame when the image is promoted to a
   fullscreen/dialog surface; no source pixels are cropped or stretched. */
[data-testid="stImageFullscreen"] img,
[data-testid="stImageViewer"] img,
[aria-modal="true"] img,
[role="dialog"] img,
[data-testid="stImage"] img:fullscreen {{ width:auto !important; height:auto !important;
  max-width:94vw !important; max-height:88vh !important; aspect-ratio:auto !important;
  object-fit:contain !important; border-radius:10px; margin:auto !important; }}
/* Keep Streamlit's native image toolbar visible; the separate multi-photo
   gallery dialog remains available when a destination has several photos. */
[class*="st-key-ite-photo-"] [data-testid="stImage"] {{ overflow:visible !important; }}
.ite-lightbox {{ display:flex; align-items:center; justify-content:center; width:100%; height:min(72vh,760px);
  min-height:280px; padding:.65rem; border-radius:18px; background:#102622; overflow:hidden; }}
.ite-lightbox img {{ display:block; width:auto; height:auto; max-width:100%; max-height:100%; object-fit:contain; margin:auto; }}
[data-testid="stDialog"] [data-testid="stDialogContent"] {{ max-height:88vh !important; overflow-y:auto !important; }}
.ite-lightbox-caption {{ color:#E9F1ED; text-align:center; font-size:.82rem; padding:.35rem .2rem .1rem; }}
[data-testid="stDialog"] [data-testid="stDialogContent"] {{ background:#FAF7F0 !important; }}
.photo-credit {{ color:#4F675D !important; font-size:.72rem; line-height:1.45; margin:.34rem 0 .62rem; overflow-wrap:anywhere; }}
.photo-credit a {{ color:var(--ite-accent) !important; text-decoration:underline; }}
.small-note,.muted {{ color:#52685F !important; font-size:.78rem; }}
.destination-card-title {{ color:#153C35; font-size:1.12rem; font-weight:900; margin:.4rem 0 .1rem; }}
.destination-count {{ display:flex; align-items:baseline; gap:.48rem; padding:.62rem .76rem; border-radius:12px;
  background:var(--ite-accent-soft); margin:.48rem 0 .7rem; color:#526A61; font-size:.78rem; }}
.destination-count strong {{ color:var(--ite-accent); font-size:1.45rem; }}
.destination-section {{ display:flex; align-items:center; gap:.7rem; margin:.55rem 0 .85rem; color:#23483F; }}
.destination-section .line {{ height:1px; flex:1; background:rgba(21,60,53,.16); }}
.flow-title {{ color:#153C35; font-size:1.22rem; font-weight:900; letter-spacing:-.025em; margin:.15rem 0 .45rem; }}

/* Distinct editorial hero compositions under one common brand system */
.editorial-hero {{ position:relative; overflow:hidden; min-height:330px; border-radius:24px; display:flex; align-items:center;
  padding:2.35rem 2.45rem; margin:.35rem 0 1.1rem; background:linear-gradient(120deg,{theme['hero_a']},{theme['hero_b']} 66%,{theme['hero_c']});
  border:1px solid rgba(255,255,255,.45); box-shadow:0 16px 36px rgba(57,58,41,.13); }}
.editorial-hero::after {{ content:""; position:absolute; right:-5%; bottom:-45%; width:390px; height:390px; border-radius:50%;
  border:1px solid rgba(255,255,255,.20); box-shadow:0 0 0 28px rgba(255,255,255,.055),0 0 0 60px rgba(255,255,255,.035); }}
.editorial-hero__copy {{ max-width:760px; color:#fff; position:relative; z-index:1; }}
.editorial-hero__copy > span,.editorial-panel > span,.service-editorial-copy > span {{ display:block; font-size:.68rem; font-weight:900;
  letter-spacing:.18em; text-transform:uppercase; color:#FFD27D; margin-bottom:.72rem; }}
.editorial-hero h1,.editorial-panel h1,.service-editorial-copy h1 {{ color:#FFFDF7 !important; font-size:clamp(2.1rem,4vw,3.4rem);
  line-height:1.02; letter-spacing:-.052em; font-weight:950; margin:.1rem 0 .82rem; }}
.editorial-hero p,.editorial-panel p,.service-editorial-copy p {{
  color:rgba(255,252,244,.94) !important;
  -webkit-text-fill-color:rgba(255,252,244,.94) !important;
  font-size:1rem; line-height:1.65; max-width:700px; margin:0;
}}
.hero-tagline {{ color:rgba(255,249,233,.86); font-size:.78rem; margin-top:1rem; letter-spacing:.02em; }}
.editorial-panel {{ padding:1.9rem 2rem; border-radius:22px; min-height:285px; display:flex; flex-direction:column; justify-content:center;
  border:1px solid rgba(255,255,255,.30); box-shadow:0 15px 32px rgba(45,45,37,.13); margin:.35rem 0 1rem; }}
.editorial-panel--discover {{ background:linear-gradient(128deg,#35377E,#6258C6 64%,#A96B9D); }}
.editorial-panel--plan {{ background:linear-gradient(115deg,#783929,#C65F32 63%,#E8A642); }}
.editorial-panel--hotels {{ background:linear-gradient(125deg,#104B62,#087D98 65%,#45AFA0); }}
.editorial-panel--about {{ background:linear-gradient(120deg,#28465E,#4B7899 65%,#A68B5A); }}
.editorial-panel--wishlist {{ background:linear-gradient(120deg,#612B4D,#A94777 65%,#D9859A); }}
.editorial-panel--plan .plan-steps {{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1rem; color:#FFF8E9; font-size:.76rem; }}
.plan-steps b {{ padding:.45rem .68rem; border:1px solid rgba(255,255,255,.28); border-radius:999px; background:rgba(255,255,255,.12); }}
.service-editorial-copy {{ padding:1.9rem 2rem; border-radius:22px; background:linear-gradient(125deg,#28543A,#6A8D3D 62%,#C39A42);
  border:1px solid rgba(255,255,255,.30); display:flex; flex-direction:column; justify-content:center; min-height:285px;
  box-shadow:0 15px 32px rgba(45,45,37,.13); }}
.service-shortcuts {{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1.05rem; }}
.service-shortcuts b {{ font-size:.74rem; color:#FFF9EA; padding:.46rem .68rem; border-radius:999px;
  border:1px solid rgba(255,255,255,.28); background:rgba(255,255,255,.12); }}

/* Intentional illustrated fallback — never an unrelated or misleading photo */
.visual-fallback {{ position:relative; overflow:hidden; min-height:218px; height:218px; border-radius:15px;
  padding:1.25rem 1.35rem; display:flex; align-items:flex-end; isolation:isolate;
  background:linear-gradient(125deg,var(--vf-a),var(--vf-b) 62%,var(--vf-c)); color:#fff;
  border:1px solid rgba(255,255,255,.38); box-shadow:inset 0 1px rgba(255,255,255,.18); }}
.visual-fallback--hero {{ min-height:340px; height:340px; }}
.visual-fallback::before {{ content:''; position:absolute; z-index:-1; width:230px; height:230px; right:3%; top:-34%;
  border-radius:50%; background:rgba(255,255,255,.15); box-shadow:0 0 0 24px rgba(255,255,255,.06),0 0 0 52px rgba(255,255,255,.035); }}
.visual-fallback::after {{ content:''; position:absolute; z-index:-1; left:-4%; right:-4%; bottom:-27%; height:60%;
  background:linear-gradient(140deg,rgba(4,20,24,.10),rgba(4,20,24,.42));
  clip-path:polygon(0 42%,18% 18%,34% 48%,53% 9%,75% 42%,100% 8%,100% 100%,0 100%); }}
.visual-fallback__copy {{ display:flex; flex-direction:column; gap:.26rem; max-width:86%; position:relative; z-index:1; }}
.visual-fallback__copy span {{ font-size:.57rem; font-weight:900; letter-spacing:.17em; color:rgba(255,255,255,.82); }}
.visual-fallback__copy strong {{ color:#fff; font-size:1.35rem; line-height:1.08; font-weight:950; }}
.visual-fallback__copy small {{ color:rgba(255,255,255,.90); font-size:.76rem; }}
.visual-fallback--explore {{ --vf-a:#07564D; --vf-b:#0D8A73; --vf-c:#D99B37; }}
.visual-fallback--destination {{ --vf-a:#813D32; --vf-b:#D76843; --vf-c:#E6A33B; }}
.visual-fallback--discover {{ --vf-a:#36377E; --vf-b:#6457C9; --vf-c:#A65EAA; }}
.visual-fallback--plan {{ --vf-a:#853D2A; --vf-b:#D96A32; --vf-c:#F0B54B; }}
.visual-fallback--hotels {{ --vf-a:#124D69; --vf-b:#087F9B; --vf-c:#53BDAF; }}
.visual-fallback--services {{ --vf-a:#345B36; --vf-b:#688B42; --vf-c:#D7AA4D; }}
.visual-fallback--wishlist {{ --vf-a:#632E50; --vf-b:#A94777; --vf-c:#E39A9F; }}
.visual-fallback--about {{ --vf-a:#28445F; --vf-b:#4F7298; --vf-c:#C29B63; }}

.destination-banner {{ padding:1.4rem 1.6rem; border-radius:20px; color:#fff;
  background:linear-gradient(112deg,{theme['hero_a']},{theme['hero_b']} 65%,{theme['hero_c']});
  border:1px solid rgba(255,255,255,.26); margin:.28rem 0 1.1rem; box-shadow:0 12px 28px rgba(45,45,37,.12); }}
.destination-banner h2 {{ color:#fff !important; margin:.15rem 0 .35rem; }}
.destination-banner p {{ color:rgba(255,255,255,.93) !important;
  -webkit-text-fill-color:rgba(255,255,255,.93) !important; margin:0; max-width:780px; }}
.trip-day-card {{ border-radius:17px; border:1px solid rgba(21,60,53,.13); padding:1rem; background:#FFFEFA;
  box-shadow:0 7px 19px rgba(45,54,42,.06); min-width:0; }}
.section-band {{ padding:.65rem .9rem; border-left:4px solid var(--ite-accent); background:var(--ite-accent-soft);
  border-radius:0 11px 11px 0; margin:.4rem 0 .92rem; color:#21483F; }}
.site-footer {{ padding:1.45rem 0 .5rem; color:#687A72; font-size:.79rem; border-top:1px solid rgba(21,60,53,.14); margin-top:2.25rem; }}
.attraction-facts {{ display:flex; flex-wrap:wrap; gap:.45rem; margin:.58rem 0 .68rem; }}
.attraction-facts span {{ display:inline-flex; align-items:center; border-radius:999px; padding:.34rem .62rem;
  background:var(--ite-accent-soft); color:#31554A; border:1px solid var(--ite-border); font-size:.74rem; font-weight:800; }}
.guide-copy-panel {{ border-radius:21px; padding:1.7rem 1.8rem; color:#fff;
  background:linear-gradient(125deg,#075B50,#0B806F 62%,#D59B3A); min-height:100%; box-shadow:0 13px 30px rgba(45,45,37,.13); }}
.guide-copy-panel .kicker {{ color:#FFD78A; font-size:.67rem; font-weight:900; letter-spacing:.16em; text-transform:uppercase; }}
.guide-copy-panel h1 {{ color:#fff !important; font-size:clamp(2rem,3.5vw,3rem); line-height:1.02; margin:.55rem 0 .72rem; }}
.guide-copy-panel p {{ color:rgba(255,255,255,.94) !important;
  -webkit-text-fill-color:rgba(255,255,255,.94) !important; line-height:1.62; }}
.guide-action-spacer {{ display:block; width:100%; height:1rem; min-height:1rem; }}
.hotel-listing-card {{ background:#FFFEFA; border:1px solid rgba(21,60,53,.13); border-radius:16px; padding:.9rem; height:100%; }}
.hotel-listing-card h4 {{ margin:.1rem 0 .2rem; color:#153C35; }}
.provider-type-pill {{ display:inline-block; padding:.25rem .58rem; background:#EDF4DD; color:#55722A;
  border:1px solid rgba(93,125,46,.23); border-radius:999px; font-size:.73rem; font-weight:800; }}
.itinerary-day-head {{ border-radius:13px; padding:.82rem 1rem; background:linear-gradient(100deg,#863F2C,#C65F32);
  border:1px solid rgba(255,180,94,.38); margin-bottom:.68rem; }}
.itinerary-day-head strong {{ color:#FFF3D7; font-size:1.04rem; }}
.destination-grid-card {{ overflow:hidden; border-radius:17px; background:#FFFEFA; border:1px solid var(--ite-border);
  box-shadow:0 8px 22px rgba(45,54,42,.07); height:100%; min-width:0; }}
.destination-grid-card__body {{ padding:.9rem 1rem 1.05rem; min-width:0; }}
.destination-grid-card__title {{ color:#153C35; font-size:1.12rem; font-weight:900; margin:.1rem 0 .15rem; }}
[data-testid="stExpander"] {{ border-color:rgba(21,60,53,.15) !important; border-radius:14px !important; background:rgba(255,254,250,.82); }}
hr {{ border-color:rgba(21,60,53,.14) !important; }}
@media(max-width:900px) {{
  [data-testid="stMain"] .block-container {{ padding-left:1rem !important; padding-right:1rem !important; }}
  [data-testid="stSidebar"] {{ min-width:15.5rem !important; }}
  .editorial-hero {{ min-height:285px; padding:1.55rem; border-radius:20px; }}
  .editorial-panel,.service-editorial-copy {{ padding:1.4rem; min-height:0; }}
  .visual-fallback--hero {{ min-height:260px; height:260px; }}
  [class*="st-key-ite-photo-hero-"] [data-testid="stImage"] img,
  [class*="st-key-ite-photo-card-"] [data-testid="stImage"] img,
  [class*="st-key-ite-photo-gallery-"] [data-testid="stImage"] img {{ height:auto !important; max-height:72vh; }}
}}
@media(max-width:640px) {{
  [data-testid="stMain"] .block-container {{ padding:.7rem .75rem 2.5rem !important; }}
  .brandbar {{ padding:.62rem .75rem; }}
  .brandname {{ font-size:1rem; }}
  .brandbar {{ border-radius:14px; padding:.62rem .75rem; }}
  .brandmark {{ width:40px; height:40px; }}
  .editorial-hero {{ min-height:255px; padding:1.25rem; }}
  .editorial-hero h1,.editorial-panel h1,.service-editorial-copy h1 {{ font-size:2rem; }}
  [class*="st-key-ite-photo-hero-"] [data-testid="stImage"] img,
  [class*="st-key-ite-photo-card-"] [data-testid="stImage"] img,
  [class*="st-key-ite-photo-gallery-"] [data-testid="stImage"] img {{ height:auto !important; max-height:68vh; }}
  [class*="st-key-navigation_"] button {{ font-size:.74rem !important; padding:.42rem .35rem !important; }}
}}
"""
    mode = str(appearance_mode or "System").strip().title()
    dark_css = _dark_mode_css(theme)
    if mode == "Dark":
        return css + "\n" + dark_css + "\n" + _NAV_HEADER_POLISH_CSS
    if mode == "System":
        return css + "\n@media (prefers-color-scheme: dark) {\n" + dark_css + "\n}\n" + _NAV_HEADER_POLISH_CSS
    return css + "\n" + _NAV_HEADER_POLISH_CSS

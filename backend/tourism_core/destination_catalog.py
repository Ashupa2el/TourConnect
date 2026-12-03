"""Destination copy and precise landmark search anchors for India Tourism Explorer.

Image anchors are landmark names, not broad city/state phrases. This makes the
Commons title check stricter and reduces unrelated city photographs.
"""
from __future__ import annotations

import re
import pandas as pd

CITY_PROFILES = {
    "ahmedabad": {
        "state": "Gujarat", "anchor": "Sabarmati Ashram",
        "eyebrow": "CULTURE & ARCHITECTURE · GUJARAT",
        "intro": "Explore Ahmedabad's architectural and cultural places included in the supplied attraction catalogue.",
        "icon": "account_balance", "accent": "heritage", "official_url": "https://www.gujarattourism.com/",
    },
    "baratang island": {
        "state": "Andaman and Nicobar Islands", "anchor": "Limestone Caves Baratang Island",
        "eyebrow": "ISLAND LANDSCAPES · ANDAMAN AND NICOBAR",
        "intro": "Explore the island destination through the attraction records available in our catalogue. Check local transport, permits and visitor guidance with official authorities before travel.",
        "icon": "beach_access", "accent": "coast", "official_url": "https://www.andamantourism.gov.in/",
    },
    "bodh gaya": {
        "state": "Bihar", "anchor": "Mahabodhi Temple",
        "eyebrow": "BUDDHIST HERITAGE · BIHAR",
        "intro": "Explore Bodh Gaya's spiritual and heritage places represented in the supplied attraction catalogue.",
        "icon": "temple_hindu", "accent": "spiritual", "official_url": "https://tourism.bihar.gov.in/",
    },
    "bhubaneswar": {
        "state": "Odisha", "anchor": "Lingaraj Temple",
        "eyebrow": "TEMPLE CITY · ODISHA",
        "intro": "Discover Bhubaneswar's heritage and cultural attractions using the records in our catalogue.",
        "icon": "temple_hindu", "accent": "spiritual", "official_url": "https://odishatourism.gov.in/",
    },
    "gangtok": {
        "state": "Sikkim", "anchor": "Rumtek Monastery",
        "eyebrow": "HIMALAYAN CULTURE · SIKKIM",
        "intro": "Explore Gangtok's mountain-city setting and cultural attractions listed in our project catalogue.",
        "icon": "landscape", "accent": "nature", "official_url": "https://sikkimtourism.gov.in/",
    },
    "guwahati": {
        "state": "Assam", "anchor": "Kamakhya Temple",
        "eyebrow": "RIVER & SPIRITUAL HERITAGE · ASSAM",
        "intro": "Browse Guwahati's cultural and spiritual places represented in the supplied attraction records.",
        "icon": "light_mode", "accent": "spiritual", "official_url": "https://tourism.assam.gov.in/",
    },
    "lucknow": {
        "state": "Uttar Pradesh", "anchor": "Bara Imambara",
        "eyebrow": "NAWABI HERITAGE · UTTAR PRADESH",
        "intro": "Explore Lucknow's architectural and cultural landmarks included in the supplied destination records.",
        "icon": "account_balance", "accent": "heritage", "official_url": "https://uptourism.gov.in/",
    },
    "patna": {
        "state": "Bihar", "anchor": "Golghar",
        "eyebrow": "RIVERFRONT & HISTORY · BIHAR",
        "intro": "Discover Patna's historic and cultural places listed in our attraction catalogue.",
        "icon": "account_balance", "accent": "heritage", "official_url": "https://tourism.bihar.gov.in/",
    },
    "puducherry": {
        "state": "Puducherry", "anchor": "White Town Pondicherry",
        "eyebrow": "COASTAL QUARTERS · PUDUCHERRY",
        "intro": "Explore Puducherry's coastal and heritage areas through the attractions in our project catalogue.",
        "icon": "water", "accent": "coast", "official_url": "https://tourism.py.gov.in/",
    },
    "agra": {
        "state": "Uttar Pradesh", "anchor": "Taj Mahal",
        "eyebrow": "MUGHAL HERITAGE · UTTAR PRADESH",
        "intro": "Explore Agra through its Mughal-era monuments, architectural landmarks and gardens in the supplied attraction catalogue.",
        "icon": "account_balance", "accent": "heritage",
        "official_url": "https://www.incredibleindia.gov.in/en/uttar-pradesh/agra",
    },
    "amritsar": {
        "state": "Punjab", "anchor": "Golden Temple",
        "eyebrow": "SPIRITUAL HERITAGE · PUNJAB",
        "intro": "Explore Amritsar's spiritual and cultural places, with attraction details drawn from the project catalogue.",
        "icon": "temple_hindu", "accent": "spiritual",
        "official_url": "https://punjabtourism.punjab.gov.in/",
    },
    "bengaluru": {
        "state": "Karnataka", "anchor": "Vidhana Soudha",
        "eyebrow": "CITY & CULTURE · KARNATAKA",
        "intro": "Discover Bengaluru's cultural landmarks and green spaces through the places listed in our attraction catalogue.",
        "icon": "location_city", "accent": "city",
        "official_url": "https://karnatakatourism.org/",
    },
    "chennai": {
        "state": "Tamil Nadu", "anchor": "Kapaleeshwarar Temple",
        "eyebrow": "TEMPLES & COASTAL CULTURE · TAMIL NADU",
        "intro": "Explore Chennai's cultural landmarks and coastal-city attractions from the supplied catalogue.",
        "icon": "water", "accent": "coast",
        "official_url": "https://www.tamilnadutourism.tn.gov.in/",
    },
    "darjeeling": {
        "state": "West Bengal", "anchor": "Darjeeling Himalayan Railway",
        "eyebrow": "HILLS & TEA COUNTRY · WEST BENGAL",
        "intro": "Browse hill-country attractions and scenic places listed for Darjeeling in our project catalogue.",
        "icon": "train", "accent": "nature",
        "official_url": "https://www.wbtourism.gov.in/",
    },
    "delhi": {
        "state": "Delhi", "anchor": "India Gate",
        "eyebrow": "CAPITAL HERITAGE · DELHI",
        "intro": "Explore the capital's historic landmarks, memorials and cultural places using records from our attraction catalogue.",
        "icon": "account_balance", "accent": "heritage",
        "official_url": "https://www.incredibleindia.gov.in/en/delhi",
    },
    "goa": {
        "state": "Goa", "anchor": "Basilica of Bom Jesus",
        "eyebrow": "COASTAL CULTURE · GOA",
        "intro": "Discover Goa's heritage, beaches and nature attractions represented in our destination catalogue.",
        "icon": "beach_access", "accent": "coast",
        "official_url": "https://goa-tourism.com/",
    },
    "hampi": {
        "state": "Karnataka", "anchor": "Hampi Stone Chariot",
        "eyebrow": "WORLD HERITAGE · KARNATAKA",
        "intro": "Explore the historic landscape of Hampi through its archaeological and cultural attractions in our catalogue.",
        "icon": "terrain", "accent": "heritage",
        "official_url": "https://karnatakatourism.org/",
    },
    "hyderabad": {
        "state": "Telangana", "anchor": "Charminar Hyderabad",
        "eyebrow": "DECCAN HERITAGE · TELANGANA",
        "intro": "Browse Hyderabad's architectural, cultural and urban attractions listed in our project catalogue.",
        "icon": "location_city", "accent": "city",
        "official_url": "https://tourism.telangana.gov.in/",
    },
    "jaipur": {
        "state": "Rajasthan", "anchor": "Hawa Mahal",
        "eyebrow": "ROYAL RAJASTHAN · PINK CITY",
        "intro": "Explore Jaipur's forts, palaces and historic streets through the attractions recorded in our destination catalogue.",
        "icon": "castle", "accent": "heritage",
        "official_url": "https://www.tourism.rajasthan.gov.in/jaipur.html",
    },
    "jodhpur": {
        "state": "Rajasthan", "anchor": "Mehrangarh Fort",
        "eyebrow": "BLUE CITY · RAJASTHAN",
        "intro": "Discover Jodhpur's historic architecture and city attractions from the supplied catalogue.",
        "icon": "castle", "accent": "heritage",
        "official_url": "https://www.tourism.rajasthan.gov.in/",
    },
    "kochi": {
        "state": "Kerala", "anchor": "Chinese Fishing Nets",
        "eyebrow": "BACKWATERS & CULTURE · KERALA",
        "intro": "Explore Kochi's harbour, historic quarters and cultural attractions from the supplied destination records.",
        "icon": "sailing", "accent": "coast",
        "official_url": "https://www.keralatourism.org/",
    },
    "kolkata": {
        "state": "West Bengal", "anchor": "Victoria Memorial",
        "eyebrow": "COLONIAL & CULTURAL HERITAGE · WEST BENGAL",
        "intro": "Discover Kolkata's architectural, cultural and riverside attractions through our catalogue.",
        "icon": "account_balance", "accent": "heritage",
        "official_url": "https://www.wbtourism.gov.in/",
    },
    "leh": {
        "state": "Ladakh", "anchor": "Leh Palace",
        "eyebrow": "HIMALAYAN LANDSCAPES · LADAKH",
        "intro": "Explore high-altitude landscapes and cultural places listed for Ladakh in the attraction catalogue.",
        "icon": "landscape", "accent": "nature",
        "official_url": "https://ladakh.nic.in/tourism/",
    },
    "madurai": {
        "state": "Tamil Nadu", "anchor": "Meenakshi Amman Temple",
        "eyebrow": "TEMPLE ARCHITECTURE · TAMIL NADU",
        "intro": "Explore Madurai's temple architecture and cultural places included in the supplied attraction records.",
        "icon": "temple_hindu", "accent": "spiritual",
        "official_url": "https://www.tamilnadutourism.tn.gov.in/",
    },
    "mathura": {
        "state": "Uttar Pradesh", "anchor": "Krishna Janmabhoomi",
        "eyebrow": "BRAJ CULTURE · UTTAR PRADESH",
        "intro": "Explore Mathura's spiritual and cultural places, with ratings and entry information where available in the source dataset.",
        "icon": "temple_hindu", "accent": "spiritual",
        "official_url": "https://uptourism.gov.in/",
    },
    "mumbai": {
        "state": "Maharashtra", "anchor": "Gateway of India",
        "eyebrow": "CITY & COAST · MAHARASHTRA",
        "intro": "Discover Mumbai's waterfront, architecture and cultural attractions represented in our catalogue.",
        "icon": "location_city", "accent": "city",
        "official_url": "https://www.maharashtratourism.gov.in/",
    },
    "mysuru": {
        "state": "Karnataka", "anchor": "Mysore Palace",
        "eyebrow": "ROYAL HERITAGE · KARNATAKA",
        "intro": "Explore Mysuru's royal heritage and cultural attractions through the records in our catalogue.",
        "icon": "castle", "accent": "heritage",
        "official_url": "https://karnatakatourism.org/",
    },
    "mysore": {
        "state": "Karnataka", "anchor": "Mysore Palace",
        "eyebrow": "ROYAL HERITAGE · KARNATAKA",
        "intro": "Explore Mysuru's royal heritage and cultural attractions through the records in our catalogue.",
        "icon": "castle", "accent": "heritage",
        "official_url": "https://karnatakatourism.org/",
    },
    "rishikesh": {
        "state": "Uttarakhand", "anchor": "Lakshman Jhula",
        "eyebrow": "RIVER & ADVENTURE · UTTARAKHAND",
        "intro": "Explore riverfront, spiritual and outdoor attractions listed for Rishikesh in our catalogue.",
        "icon": "park", "accent": "nature",
        "official_url": "https://uttarakhandtourism.gov.in/",
    },
    "shimla": {
        "state": "Himachal Pradesh", "anchor": "Christ Church Shimla",
        "eyebrow": "HILL STATION · HIMACHAL PRADESH",
        "intro": "Browse Shimla's heritage and hill-station attractions from our supplied destination records.",
        "icon": "landscape", "accent": "nature",
        "official_url": "https://himachaltourism.gov.in/",
    },
    "srinagar": {
        "state": "Jammu and Kashmir", "anchor": "Dal Lake",
        "eyebrow": "VALLEYS & LAKES · JAMMU AND KASHMIR",
        "intro": "Discover lake, garden and cultural attractions listed for Srinagar in the project catalogue.",
        "icon": "landscape", "accent": "nature",
        "official_url": "https://jktdc.co.in/",
    },
    "udaipur": {
        "state": "Rajasthan", "anchor": "Lake Pichola",
        "eyebrow": "LAKES & PALACES · RAJASTHAN",
        "intro": "Explore Udaipur's lakefront and architectural attractions included in our supplied destination records.",
        "icon": "wb_twilight", "accent": "coast",
        "official_url": "https://www.tourism.rajasthan.gov.in/",
    },
    "varanasi": {
        "state": "Uttar Pradesh", "anchor": "Dashashwamedh Ghat Varanasi",
        "eyebrow": "RIVER & SPIRITUAL HERITAGE · UTTAR PRADESH",
        "intro": "Explore Varanasi's riverfront and spiritual places represented in our attraction catalogue.",
        "icon": "light_mode", "accent": "spiritual",
        "official_url": "https://uptourism.gov.in/",
    },
    "visakhapatnam": {
        "state": "Andhra Pradesh", "anchor": "RK Beach",
        "eyebrow": "COASTAL CITY · ANDHRA PRADESH",
        "intro": "Browse Visakhapatnam's coastal and urban attractions using our supplied catalogue.",
        "icon": "water", "accent": "coast",
        "official_url": "https://tourism.ap.gov.in/",
    },
    "vrindavan": {
        "state": "Uttar Pradesh", "anchor": "Banke Bihari Temple",
        "eyebrow": "BRAJ CULTURE · UTTAR PRADESH",
        "intro": "Explore Vrindavan's spiritual and cultural places, with source ratings and details where available.",
        "icon": "temple_hindu", "accent": "spiritual",
        "official_url": "https://uptourism.gov.in/",
    },
}

ATTRACTION_ANCHORS = {
    "taj mahal": "Taj Mahal", "india gate": "India Gate", "hawa mahal": "Hawa Mahal",
    "red fort": "Red Fort", "qutub minar": "Qutub Minar", "qutb minar": "Qutb Minar",
    "charminar": "Charminar", "gateway of india": "Gateway of India",
    "victoria memorial": "Victoria Memorial", "golden temple": "Golden Temple",
    "harmandir sahib": "Harmandir Sahib", "mysore palace": "Mysore Palace",
    "meenakshi amman temple": "Meenakshi Amman Temple", "pangong tso": "Pangong Tso",
    # The Rann Utsav image anchor is the surrounding Rann of Kutch landscape,
    # not an assertion that the photograph depicts a festival event.
    "rann utsav": "Rann of Kutch", "radhanagar beach": "Radhanagar Beach",
    "ramakrishna beach": "RK Beach",
    "lake pichola": "Lake Pichola Udaipur", "prem mandir": "Prem Mandir Vrindavan",
    "akshardham temple": "Akshardham Temple Delhi", "humayun's tomb": "Humayun's Tomb",
    "agrasen ki baoli": "Agrasen ki Baoli Delhi",
    "waste to wonder park": "Waste to Wonder Park Delhi",
    "sunder nursery": "Sunder Nursery Delhi", "lotus temple": "Lotus Temple Delhi",
    "jantar mantar": "Jantar Mantar Delhi", "amber fort": "Amber Fort Jaipur",
    "city palace": "City Palace Jaipur", "jaigarh fort": "Jaigarh Fort Jaipur",
    "calangute beach": "Calangute Beach Goa", "basilica of bom jesus": "Basilica Bom Jesus Goa",
    "fort aguada": "Fort Aguada Goa", "dudhsagar falls": "Dudhsagar Falls Goa",
    "chapora fort": "Chapora Fort Goa", "se cathedral": "Se Cathedral Old Goa",
    "golconda fort": "Golconda Fort Hyderabad", "hussain sagar lake": "Hussain Sagar Lake Hyderabad",
    "salar jung museum": "Salar Jung Museum Hyderabad", "qutb shahi tombs": "Qutb Shahi Tombs Hyderabad",
    "marine drive": "Marine Drive Mumbai", "elephanta caves": "Elephanta Caves Mumbai",
    "howrah bridge": "Howrah Bridge Kolkata", "dakshineswar kali temple": "Dakshineswar Kali Temple",
    "kashi vishwanath temple": "Kashi Vishwanath Temple Varanasi",
    "krishna janmabhoomi": "Krishna Janmabhoomi Mathura",
    "limestone caves": "Limestone Caves Baratang Island",
    "agrasen ki baoli": "Agrasen ki Baoli Delhi",
    "hawa mahal": "Hawa Mahal Jaipur",
    "india gate": "India Gate New Delhi",
    "taj mahal": "Taj Mahal Agra",
    "charminar": "Charminar Hyderabad",
    "gateway of india": "Gateway of India Mumbai",
    "victoria memorial": "Victoria Memorial Kolkata",
    "golden temple": "Golden Temple Amritsar",
    "pangong tso": "Pangong Tso Ladakh",
    "lake pichola": "Lake Pichola Udaipur",
    "dudhsagar falls": "Dudhsagar Falls Goa",
    "palolem beach": "Palolem Beach Goa",
    "howrah bridge": "Howrah Bridge Kolkata",
    "qutub minar": "Qutub Minar Delhi",
}


def destination_photo_query(city: str, state: str = "") -> str:
    """Return a distinctive landmark anchor for a city, not a broad image query."""
    key = str(city or "").strip().casefold()
    profile = CITY_PROFILES.get(key)
    if profile:
        return profile["anchor"]
    city_text = str(city or "").strip()
    state_text = str(state or "").strip()
    # Do not search broad city names for unknown places: filenames that merely
    # contain a city token can be unrelated street, traffic or indoor photos.
    # An intentional illustrated fallback is better than a misleading image.
    return ""


def attraction_photo_query(name: str, city: str = "", state: str = "") -> str:
    """Return a specific image-search anchor for an attraction record."""
    name_text = str(name or "").strip()
    key = name_text.casefold().replace("’", "'")
    if key in ATTRACTION_ANCHORS:
        return ATTRACTION_ANCHORS[key]
    # Multi-word names are usually distinctive enough. Add the city only for
    # very short or generic attraction names to disambiguate them.
    tokens = [part for part in name_text.split() if part]
    generic = {"temple", "fort", "lake", "beach", "park", "cave", "palace", "museum", "waterfall"}
    if len(tokens) >= 2 and not (len(tokens) == 1 or tokens[0].casefold() in generic):
        return name_text
    return " ".join(part for part in (name_text, city, state) if str(part or "").strip())


def attraction_photo_query_variants(name: str, city: str = "", state: str = "") -> tuple[str, ...]:
    """Return conservative, ordered Commons search anchors for one attraction.

    Start with the curated/landmark anchor, then retry with the source attraction
    name and its location. Each candidate remains tied to the same attraction;
    the caller accepts only galleries that pass Commons licence and image checks.
    """
    name_text = str(name or "").strip()
    city_text = str(city or "").strip()
    state_text = str(state or "").strip()
    primary = attraction_photo_query(name_text, city_text, state_text)
    candidates = [primary]
    if name_text:
        candidates.append(name_text)
        if city_text:
            candidates.append(f"{name_text} {city_text}")
        if city_text and state_text:
            candidates.append(f"{name_text} {city_text} {state_text}")
    seen: set[str] = set()
    ordered: list[str] = []
    for candidate in candidates:
        clean = re.sub(r"\s+", " ", str(candidate or "")).strip()
        key = clean.casefold()
        if clean and key not in seen:
            seen.add(key)
            ordered.append(clean)
    return tuple(ordered)


def destination_profile(city: str, state: str) -> dict[str, str]:
    """Return a restrained editorial profile, with a factual generic fallback."""
    key = str(city or "").strip().casefold()
    profile = dict(CITY_PROFILES.get(key, {}))
    if not profile:
        profile = {
            "eyebrow": f"DISCOVER {str(state or 'INDIA').upper()}",
            "intro": f"Explore {city} through the attractions, accommodation listings and travel-service records available in this project catalogue.",
            "icon": "location_on", "accent": "explore", "official_url": "https://www.incredibleindia.gov.in/en",
        }
    profile.setdefault("state", state)
    profile.setdefault("anchor", destination_photo_query(city, state))
    return profile


def best_destination_photo_query(city: str, state: str = "", attractions=None) -> str:
    """Choose a precise landmark photo anchor from a city profile or its dataset.

    Unknown cities are not searched by name alone. If no curated city profile is
    available, the helper selects the best-rated attraction from the matching
    city/state rows and uses that landmark as the image query. This reduces
    unrelated traffic/street photos in destination cards.
    """
    city_text = str(city or "").strip()
    state_text = str(state or "").strip()
    if not city_text:
        return ""

    curated = destination_photo_query(city_text, state_text)
    if curated:
        return curated

    if attractions is None or getattr(attractions, "empty", True):
        return ""
    required = {"city", "state", "attraction_name"}
    if not required.issubset(set(getattr(attractions, "columns", []))):
        return ""

    city_mask = attractions["city"].fillna("").astype(str).str.strip().str.casefold().eq(city_text.casefold())
    state_mask = attractions["state"].fillna("").astype(str).str.strip().str.casefold().eq(state_text.casefold())
    matching = attractions.loc[city_mask & state_mask].copy()
    if matching.empty:
        return ""
    if "google_rating" in matching.columns:
        matching["_photo_rating"] = pd.to_numeric(matching["google_rating"], errors="coerce")
        matching = matching.sort_values("_photo_rating", ascending=False, na_position="last")

    for _, row in matching.iterrows():
        name = str(row.get("attraction_name") or "").strip()
        anchor = attraction_photo_query(name, city_text, state_text)
        tokens = [token for token in re.findall(r"[a-z0-9]+", anchor.casefold()) if len(token) > 2]
        if len(set(tokens)) >= 2:
            return anchor
    return ""

"""Live weather and licence-aware destination photography helpers.

This module deliberately keeps network calls small and cache-friendly. Weather
coordinates come from Open-Meteo's India-filtered geocoder, with a curated
city-centre coordinate fallback for frequently used Indian destinations.
Wikimedia Commons images are only returned when the file title matches the
requested landmark and the file metadata reports an eligible reuse licence.
"""
from __future__ import annotations

from html import unescape
import json
import os
import re
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from typing import Any

from src.curated_photos import curated_photo_candidates

OPEN_METEO_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"

# Wikimedia asks API clients to use a meaningful User-Agent and to keep
# concurrent requests low. A deployer may provide a contact address.
_CONTACT = os.environ.get("ITE_CONTACT_EMAIL", "").strip()
USER_AGENT = (
    f"IndiaTourismExplorer/1.16.0 (student educational project; contact: {_CONTACT})"
    if _CONTACT else
    "IndiaTourismExplorer/1.16.0 (student educational project; set ITE_CONTACT_EMAIL for contact details)"
)

_WMO_WEATHER = {
    0: ("Clear sky", "wb_sunny"), 1: ("Mainly clear", "partly_cloudy_day"),
    2: ("Partly cloudy", "partly_cloudy_day"), 3: ("Overcast", "cloud"),
    45: ("Fog", "foggy"), 48: ("Depositing rime fog", "foggy"),
    51: ("Light drizzle", "rainy"), 53: ("Moderate drizzle", "rainy"),
    55: ("Dense drizzle", "rainy"), 56: ("Light freezing drizzle", "weather_snowy"),
    57: ("Dense freezing drizzle", "weather_snowy"), 61: ("Slight rain", "rainy"),
    63: ("Moderate rain", "rainy"), 65: ("Heavy rain", "rainy"),
    66: ("Light freezing rain", "weather_snowy"), 67: ("Heavy freezing rain", "weather_snowy"),
    71: ("Slight snow", "weather_snowy"), 73: ("Moderate snow", "weather_snowy"),
    75: ("Heavy snow", "weather_snowy"), 77: ("Snow grains", "weather_snowy"),
    80: ("Slight rain showers", "rainy"), 81: ("Moderate rain showers", "rainy"),
    82: ("Violent rain showers", "rainy"), 85: ("Slight snow showers", "weather_snowy"),
    86: ("Heavy snow showers", "weather_snowy"), 95: ("Thunderstorm", "thunderstorm"),
    96: ("Thunderstorm with slight hail", "thunderstorm"),
    99: ("Thunderstorm with heavy hail", "thunderstorm"),
}

# Approximate city-centre coordinates for common destinations in our dataset.
# These are used only when the geocoder cannot resolve a known city; no
# weather values are fabricated. The forecast still comes from Open-Meteo.
INDIA_CITY_COORDINATES: dict[str, tuple[float, float, str]] = {
    "agra": (27.1767, 78.0081, "Uttar Pradesh"),
    "bangalore": (12.9716, 77.5946, "Karnataka"),
    "ahmedabad": (23.0225, 72.5714, "Gujarat"),
    "amritsar": (31.6340, 74.8723, "Punjab"),
    "ayodhya": (26.7990, 82.2040, "Uttar Pradesh"),
    "bengaluru": (12.9716, 77.5946, "Karnataka"),
    "bhopal": (23.2599, 77.4126, "Madhya Pradesh"),
    "chennai": (13.0827, 80.2707, "Tamil Nadu"),
    "madras": (13.0827, 80.2707, "Tamil Nadu"),
    "coimbatore": (11.0168, 76.9558, "Tamil Nadu"),
    "darjeeling": (27.0410, 88.2663, "West Bengal"),
    "dehradun": (30.3165, 78.0322, "Uttarakhand"),
    "delhi": (28.6139, 77.2090, "Delhi"),
    "new delhi": (28.6139, 77.2090, "Delhi"),
    "delhi ncr": (28.6139, 77.2090, "Delhi"),
    "nct of delhi": (28.6139, 77.2090, "Delhi"),
    "national capital territory of delhi": (28.6139, 77.2090, "Delhi"),
    "guwahati": (26.1445, 91.7362, "Assam"),
    "goa": (15.4909, 73.8278, "Goa"),  # Panaji city-centre reference
    "agonda": (15.0097, 73.9908, "Goa"),
    "baratang island": (12.1540, 92.7730, "Andaman and Nicobar Islands"),
    "port blair": (11.6234, 92.7265, "Andaman and Nicobar Islands"),
    "havelock island": (12.0333, 92.9833, "Andaman and Nicobar Islands"),
    "swaraj dweep": (12.0333, 92.9833, "Andaman and Nicobar Islands"),
    "rann of kutch": (23.7337, 69.8597, "Gujarat"),
    "kevadiya": (21.8846, 73.6847, "Gujarat"),
    "kevadia": (21.8846, 73.6847, "Gujarat"),
    "lonavala": (18.7546, 73.4062, "Maharashtra"),
    "dwarka": (22.2442, 68.9685, "Gujarat"),
    "junagadh": (21.5222, 70.4579, "Gujarat"),
    "bhuj": (23.241999, 69.6669, "Gujarat"),
    "vadodara": (22.3072, 73.1812, "Gujarat"),
    "jaisalmer": (26.9157, 70.9083, "Rajasthan"),
    "pushkar": (26.4899, 74.5511, "Rajasthan"),
    "ajmer": (26.4499, 74.6399, "Rajasthan"),
    "mount abu": (24.5926, 72.7156, "Rajasthan"),
    "bikaner": (28.0229, 73.3119, "Rajasthan"),
    "alappuzha": (9.4981, 76.3388, "Kerala"),
    "munnar": (10.0889, 77.0595, "Kerala"),
    "anjuna": (15.5736, 73.7407, "Goa"),
    "calangute": (15.5439, 73.7553, "Goa"),
    "hyderabad": (17.3850, 78.4867, "Telangana"),
    "indore": (22.7196, 75.8577, "Madhya Pradesh"),
    "jaipur": (26.9124, 75.7873, "Rajasthan"),
    "jodhpur": (26.2389, 73.0243, "Rajasthan"),
    "kochi": (9.9312, 76.2673, "Kerala"),
    "kolkata": (22.5726, 88.3639, "West Bengal"),
    "calcutta": (22.5726, 88.3639, "West Bengal"),
    "leh": (34.1526, 77.5771, "Ladakh"),
    "lucknow": (26.8467, 80.9462, "Uttar Pradesh"),
    "madurai": (9.9252, 78.1198, "Tamil Nadu"),
    "manali": (32.2396, 77.1887, "Himachal Pradesh"),
    "mathura": (27.4924, 77.6737, "Uttar Pradesh"),
    "mumbai": (19.0760, 72.8777, "Maharashtra"),
    "bombay": (19.0760, 72.8777, "Maharashtra"),
    "mysuru": (12.2958, 76.6394, "Karnataka"),
    "mysore": (12.2958, 76.6394, "Karnataka"),
    "trivandrum": (8.5241, 76.9366, "Kerala"),
    "thiruvananthapuram": (8.5241, 76.9366, "Kerala"),
    "kozhikode": (11.2588, 75.7804, "Kerala"),
    "calicut": (11.2588, 75.7804, "Kerala"),
    "nainital": (29.3919, 79.4542, "Uttarakhand"),
    "panaji": (15.4909, 73.8278, "Goa"),
    "panjim": (15.4909, 73.8278, "Goa"),
    "patna": (25.5941, 85.1376, "Bihar"),
    "raipur": (21.2514, 81.6296, "Chhattisgarh"),
    "ranchi": (23.3441, 85.3096, "Jharkhand"),
    "shillong": (25.5788, 91.8933, "Meghalaya"),
    "thiruvananthapuram": (8.5241, 76.9366, "Kerala"),
    "pune": (18.5204, 73.8567, "Maharashtra"),
    "prayagraj": (25.4358, 81.8463, "Uttar Pradesh"),
    "rishikesh": (30.0869, 78.2676, "Uttarakhand"),
    "shimla": (31.1048, 77.1734, "Himachal Pradesh"),
    "srinagar": (34.0837, 74.7973, "Jammu and Kashmir"),
    "udaipur": (24.5854, 73.7125, "Rajasthan"),
    "varanasi": (25.3176, 82.9739, "Uttar Pradesh"),
    "visakhapatnam": (17.6868, 83.2185, "Andhra Pradesh"),
    "vizag": (17.6868, 83.2185, "Andhra Pradesh"),
    "vishakhapatnam": (17.6868, 83.2185, "Andhra Pradesh"),
    "vrindavan": (27.5806, 77.7006, "Uttar Pradesh"),
}

_STATE_ALIASES = {
    "delhi": {"delhi", "national capital territory of delhi", "nct of delhi"},
    "jammu and kashmir": {"jammu and kashmir", "jammu & kashmir", "j and k"},
    "odisha": {"odisha", "orissa"},
    "uttarakhand": {"uttarakhand", "uttaranchal"},
    "andaman and nicobar islands": {"andaman and nicobar islands", "andaman & nicobar islands"},
}

_IMAGE_QUERY_STOPWORDS = {
    "the", "of", "in", "at", "on", "and", "by", "from", "near", "for", "a", "an",
    "photo", "photos", "photograph", "photography", "image", "images", "file", "view",
    "beautiful", "best", "tourism", "tourist", "travel", "destination", "landmark",
    "monument", "state", "city", "town",
}
_GENERIC_IMAGE_TOKENS = {
    "temple", "lake", "fort", "palace", "beach", "cave", "museum", "monument",
    "park", "garden", "church", "waterfall", "hill", "mountain", "river", "city",
}

# Curated Wikimedia Commons file titles for the most frequently shown
# destinations. These are file-page titles, not hard-coded image URLs: every
# request still fetches current image metadata and passes the same licence,
# dimensions, attribution and host validation as a normal Commons search.
_PAPIKONDALU_FILE_TITLES = (
    "Papikondalu-Andhra Pradesh-India.jpg",
    "Papikondalu view 40.JPG",
    "Papikondalu & Godavari 19.jpg",
)
_CUBBON_PARK_FILE_TITLES = (
    "Cubbon Park-Bangalore.jpg",
    "Cubbon Park.jpg",
    "Cubbon Park Bengaluru Karnataka India 1.jpg",
)
_JOG_FALLS_FILE_TITLES = (
    "Jog falls, Karnataka.jpg",
    "Jog Falls Karnataka.jpg",
    "Jog Falls, Karnataka, India.jpg",
)
_ABBEY_FALLS_FILE_TITLES = (
    "Abbey Falls, Madikeri.jpg",
    "Abbey falls - Madikeri.jpg",
    "Abbey Falls Madikeri.jpg",
)

CURATED_COMMONS_FILE_TITLES: dict[str, tuple[str, ...]] = {
    "taj mahal": ("Taj Mahal - Agra, India.jpg", "Complete Taj Mahal.jpg"),
    # These file-page titles were manually checked for subject relevance. The
    # application still re-fetches live Commons metadata and validates licence,
    # dimensions, attribution, URL host and image bytes before displaying them.
    "india gate": ("India Gate New Delhi.jpg", "India gate new delhi.jpg"),
    "hawa mahal": (
        "Hawa Mahal, Jaipur, Rajasthan, India in 2026.jpg",
        "Hawa Mahal - Jaipur, India.jpg", "Hawa Mahal in Jaipur India.jpg",
    ),
    "basilica of bom jesus": (
        "Basilica of Bom Jesus, Goa.JPG", "Basilica of Bom Jesus Goa.jpg",
        "Basilica of Bom Jesus GOA.jpg", "Bom Jesus Basilica Goa.jpg",
    ),
    "charminar": (
        "Charminar in Hyderabad, India.jpg", "Iconic Charminar in Hyderabad, India.jpg",
        "Charminar - Hyderabad.jpg",
    ),
    "charminar hyderabad": (
        "Charminar in Hyderabad, India.jpg", "Iconic Charminar in Hyderabad, India.jpg",
        "Charminar - Hyderabad.jpg",
    ),
    "gateway of india": (
        "The Gateway of India, Mumbai, Maharashtra, India.jpg", "Gateway_of_India,_Mumbai,_India.jpg",
        "Gatewayofindia.jpg",
    ),
    "victoria memorial": (
        "Victoria Memorial, Kolkata India.jpg", "Victoria Memorial Kolkata.jpg",
        "Victoria Memorial- Kolkata.JPG",
    ),
    "vidhana soudha": ("Vidhana Soudha, Bengaluru.jpg", "Vidhana Soudha in Bengaluru.jpg", "Vidhansoudha.jpg"),
    "rk beach": ("RK Beach Vizag.jpg", "RK Beach Night.jpg"),
    "golden temple": ("Golden Temple - Amritsar India.jpg", "The Golden Temple in Amritsar.jpg"),
    "pangong tso": ("Pangong Tso in Ladakh.jpg", "The Pangong tso, Ladakh.jpg"),
    "lake pichola udaipur": ("Lake Pichola Udaipur India.jpg", "Lake Pichola, Udaipur.jpg"),
    "lake pichola": ("Lake Pichola Udaipur India.jpg", "Lake Pichola, Udaipur.jpg"),
    "limestone caves baratang island": ("Lime Stone Caves, Baratang Island, Andaman , India.JPG",),
    "limestone caves": ("Lime Stone Caves, Baratang Island, Andaman , India.JPG",),
    # These title tuples are secondary verified lookups. The direct multi-photo
    # gallery catalogue normally supplies the recommendation-card photographs.
    "papikondalu": _PAPIKONDALU_FILE_TITLES,
    "papi kondalu": _PAPIKONDALU_FILE_TITLES,
    "papikondalu rajahmundry": _PAPIKONDALU_FILE_TITLES,
    "papikondalu rajahmundry andhra pradesh": _PAPIKONDALU_FILE_TITLES,
    "papikondalu andhra pradesh": _PAPIKONDALU_FILE_TITLES,
    "cubbon park": _CUBBON_PARK_FILE_TITLES,
    "cubbon park bengaluru": _CUBBON_PARK_FILE_TITLES,
    "cubbon park bengaluru karnataka": _CUBBON_PARK_FILE_TITLES,
    "cubbon park bangalore": _CUBBON_PARK_FILE_TITLES,
    "cubbon park bangalore karnataka": _CUBBON_PARK_FILE_TITLES,
    "jog falls": _JOG_FALLS_FILE_TITLES,
    "jog falls shivamogga": _JOG_FALLS_FILE_TITLES,
    "jog falls shivamogga karnataka": _JOG_FALLS_FILE_TITLES,
    "jog falls karnataka": _JOG_FALLS_FILE_TITLES,
    "jog falls shimoga": _JOG_FALLS_FILE_TITLES,
    "jog falls shimoga karnataka": _JOG_FALLS_FILE_TITLES,
    "abbey falls": _ABBEY_FALLS_FILE_TITLES,
    "abbey falls madikeri": _ABBEY_FALLS_FILE_TITLES,
    "abbey falls madikeri karnataka": _ABBEY_FALLS_FILE_TITLES,
    "abbey falls coorg": _ABBEY_FALLS_FILE_TITLES,
}


def weather_description(code: Any) -> str:
    try:
        return _WMO_WEATHER.get(int(code), ("Conditions unavailable", "thermostat"))[0]
    except (TypeError, ValueError):
        return "Conditions unavailable"


def weather_icon(code: Any) -> str:
    try:
        return _WMO_WEATHER.get(int(code), ("Conditions unavailable", "thermostat"))[1]
    except (TypeError, ValueError):
        return "thermostat"


def _get_json(url: str, timeout: int = 8) -> dict[str, Any]:
    """Fetch JSON with one polite retry for Wikimedia/Open-Meteo transient limits."""
    for attempt in range(2):
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("The live-data service returned an unexpected response.")
            if payload.get("error"):
                raise ValueError(str(payload.get("reason") or "The live-data service returned an error."))
            return payload
        except HTTPError as exc:
            if attempt == 0 and exc.code in {429, 503}:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    delay = float(retry_after) if retry_after else 5.0
                except (TypeError, ValueError):
                    delay = 5.0
                if delay <= 5.0:
                    import time
                    time.sleep(max(1.0, delay))
                    continue
            raise
    raise RuntimeError("The live-data service could not be reached after retrying.")


def _normalise_location(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def _state_match(candidate_admin1: str, requested_state: str) -> bool:
    candidate = _normalise_location(candidate_admin1)
    requested = _normalise_location(requested_state)
    if not requested:
        return True
    aliases = _STATE_ALIASES.get(requested_state.casefold(), {requested_state.casefold()})
    normalised_aliases = {_normalise_location(alias) for alias in aliases}
    return candidate in normalised_aliases or any(
        alias and (alias in candidate or candidate in alias) for alias in normalised_aliases
    )


def select_geocoding_result(results: list[dict[str, Any]], city: str, state: str = "") -> dict[str, Any] | None:
    """Select a plausible Indian settlement, preferring exact city and state matches."""
    if not results:
        return None
    city_norm = _normalise_location(city)
    exact = [item for item in results if _normalise_location(item.get("name")) == city_norm]
    candidates = exact or [
        item for item in results
        if city_norm and city_norm in _normalise_location(item.get("name"))
    ]
    if not candidates:
        return None

    if state:
        state_matches = [
            item for item in candidates
            if _state_match(str(item.get("admin1") or ""), state)
        ]
        # Do not silently choose a same-named city in another state when the
        # geocoder returned multiple exact-name candidates.
        if state_matches:
            candidates = state_matches
        elif len(candidates) > 1:
            return None

    feature_priority = {"PPLC": 5, "PPLA": 4, "PPLA2": 3, "PPLA3": 2, "PPL": 1}

    def sort_key(item: dict[str, Any]) -> tuple[int, int]:
        try:
            population = int(item.get("population") or 0)
        except (TypeError, ValueError):
            population = 0
        return feature_priority.get(str(item.get("feature_code") or ""), 0), population

    return max(candidates, key=sort_key)


def _known_city_fallback(city: str, state: str = "") -> dict[str, Any] | None:
    """Return labelled approximate coordinates for a known Indian city alias.

    Some source files use values such as ``Delhi, Delhi`` or ``Vizag`` while
    Open-Meteo may return ``New Delhi``. We normalise familiar historical names
    and strip a trailing state qualifier only when it matches a known state.
    The coordinates remain approximate city-centre references; weather values
    are still fetched from Open-Meteo and are never fabricated here.
    """
    key = _normalise_location(city)
    aliases = {
        "bangalore": "bengaluru", "bombay": "mumbai", "madras": "chennai",
        "calcutta": "kolkata", "panjim": "panaji", "calicut": "kozhikode",
        "trivandrum": "thiruvananthapuram", "mysore": "mysuru",
        "vizag": "visakhapatnam", "vishakhapatnam": "visakhapatnam",
        "nct delhi": "delhi", "national capital territory of delhi": "delhi",
    }
    key = aliases.get(key, key)
    fallback = INDIA_CITY_COORDINATES.get(key)

    if fallback is None:
        # Handle a city string that accidentally includes its state, e.g.
        # "Delhi, Delhi" or "New Delhi, NCT of Delhi".
        requested_state = _normalise_location(state)
        state_names = {requested_state} if requested_state else set()
        state_names.update(
            _normalise_location(value[2]) for value in INDIA_CITY_COORDINATES.values()
        )
        state_names.update({"nct of delhi", "national capital territory of delhi", "india"})
        for candidate in sorted(INDIA_CITY_COORDINATES, key=len, reverse=True):
            prefix = candidate + " "
            if key.startswith(prefix):
                suffix = key[len(prefix):].strip()
                if suffix in state_names:
                    fallback = INDIA_CITY_COORDINATES[candidate]
                    key = candidate
                    break

    if not fallback:
        return None
    latitude, longitude, canonical_state = fallback
    display_city = city.strip().split(",", 1)[0].strip() or key.title()
    return {
        "city": display_city,
        "state": canonical_state,
        "country": "India",
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "Asia/Kolkata",
        "location_source": "curated city-centre coordinates (approximate)",
    }


def resolve_indian_city(city: str, state: str, timeout: int = 8) -> dict[str, Any]:
    """Resolve an Indian city using Open-Meteo, with a labelled coordinate fallback.

    The geocoder receives the city name and India country filter first. State is
    used to disambiguate returned results locally; this avoids strict qualifier
    failures such as 'Delhi, Delhi' versus 'National Capital Territory of Delhi'.
    """
    city = str(city or "").strip()
    state = str(state or "").strip()
    if not city:
        raise ValueError("Choose a city before requesting weather.")

    queries = [city]
    if state:
        queries.append(f"{city}, {state}")
    last_error: Exception | None = None
    for name in queries:
        query = urlencode({
            "name": name, "count": 20, "language": "en", "format": "json",
            "countryCode": "IN",
        })
        try:
            payload = _get_json(f"{OPEN_METEO_GEOCODING}?{query}", timeout=timeout)
            place = select_geocoding_result(payload.get("results") or [], city, state)
            if place and place.get("latitude") is not None and place.get("longitude") is not None:
                return {
                    "city": str(place.get("name") or city),
                    "state": str(place.get("admin1") or state),
                    "country": str(place.get("country") or "India"),
                    "latitude": float(place["latitude"]),
                    "longitude": float(place["longitude"]),
                    "timezone": str(place.get("timezone") or "Asia/Kolkata"),
                    "location_source": "Open-Meteo geocoding (GeoNames)",
                }
        except Exception as exc:
            last_error = exc

    fallback = _known_city_fallback(city, state)
    if fallback:
        # Preserve the requested state label for display if it is present.
        if state:
            fallback["state"] = state
        return fallback

    if last_error:
        raise LookupError(
            f"Could not resolve {city}, India. Geocoding service error: {last_error}"
        ) from last_error
    raise LookupError(
        f"Could not find an Indian city match for {city}. Try a nearby major city."
    )


def fetch_destination_weather(city: str, state: str, timeout: int = 8) -> dict[str, Any]:
    """Fetch model-based current weather and five-day forecast for an Indian city."""
    location = resolve_indian_city(city, state, timeout=timeout)
    weather_query = urlencode({
        "latitude": location["latitude"], "longitude": location["longitude"],
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 5, "timezone": "auto", "wind_speed_unit": "kmh",
    })
    payload = _get_json(f"{OPEN_METEO_FORECAST}?{weather_query}", timeout=timeout)
    current = payload.get("current") or {}
    if "temperature_2m" not in current or "time" not in current:
        raise ValueError("The live weather response did not contain current conditions.")

    daily = payload.get("daily") or {}
    forecast = []
    for index, forecast_date in enumerate(daily.get("time", [])):
        def daily_value(key: str):
            values = daily.get(key) or []
            return values[index] if index < len(values) else None
        forecast.append({
            "Date": forecast_date,
            "Condition": weather_description(daily_value("weather_code")),
            "High °C": daily_value("temperature_2m_max"),
            "Low °C": daily_value("temperature_2m_min"),
            "Rain chance %": daily_value("precipitation_probability_max"),
        })

    return {
        **location,
        "updated_at": str(current.get("time")),
        "temperature_c": current.get("temperature_2m"),
        "feels_like_c": current.get("apparent_temperature"),
        "humidity_pct": current.get("relative_humidity_2m"),
        "wind_kmh": current.get("wind_speed_10m"),
        "precipitation_mm": current.get("precipitation"),
        "is_day": current.get("is_day"),
        "weather_code": current.get("weather_code"),
        "condition": weather_description(current.get("weather_code")),
        "icon": weather_icon(current.get("weather_code")),
        "forecast": forecast,
    }


def _plain_text(value: Any) -> str:
    text = unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_reusable_commons_license(license_name: str) -> bool:
    """Accept public-domain/CC0 and attribution licences without NC/ND restrictions."""
    name = re.sub(r"\s+", " ", str(license_name or "").strip().casefold())
    if not name:
        return False
    if "public domain" in name or name.startswith("cc0") or "cc0" in name:
        return True
    if name.startswith("cc by") or name.startswith("cc-by"):
        return "nc" not in name and "nd" not in name
    return False


def _image_title_tokens(value: Any) -> set[str]:
    text = _plain_text(value).casefold().replace("_", " ")
    tokens = re.findall(r"[a-z0-9]+", text)
    expanded: set[str] = set()
    for token in tokens:
        if len(token) <= 1 or token in _IMAGE_QUERY_STOPWORDS:
            continue
        if token == "limestone":
            expanded.update({"lime", "stone"})
        else:
            expanded.add(token)
    return expanded


def score_commons_title_relevance(search_term: str, page_title: str) -> float:
    """Conservatively score whether a Commons filename describes the requested subject.

    The app sends a *landmark anchor* (for example ``Hawa Mahal``), not a long
    city/state query. All anchor words must occur in the title. This prevents a
    page from being accepted solely because it mentions a city such as Delhi.
    """
    wanted = _image_title_tokens(search_term)
    found = _image_title_tokens(page_title)
    if not wanted or not found:
        return 0.0
    overlap = wanted.intersection(found)
    if len(wanted) == 1:
        token = next(iter(wanted))
        # Single generic words (e.g. temple, fort, lake) are not enough to prove relevance.
        if token in _GENERIC_IMAGE_TOKENS:
            return 0.0
        return 1.0 if token in found else 0.0
    if len(overlap) != len(wanted):
        return 0.0
    return 1.0


def _metadata_value(meta: dict, key: str) -> str:
    value = meta.get(key) or {}
    if isinstance(value, dict):
        return _plain_text(value.get("value") or value.get("url") or "")
    return _plain_text(value)


def _commons_candidates(search_term: str, timeout: int, exact_phrase: bool) -> list[dict[str, Any]]:
    phrase = f'"{search_term}"' if exact_phrase else search_term
    query = urlencode({
        "action": "query", "generator": "search",
        "gsrsearch": f"{phrase} filetype:bitmap",
        "gsrnamespace": 6, "gsrwhat": "title", "gsrlimit": 30,
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1440,
        "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|UsageTerms|Credit",
        "format": "json",
    })
    payload = _get_json(f"{WIKIMEDIA_API}?{query}", timeout=timeout)
    pages = (payload.get("query") or {}).get("pages") or {}
    return list(pages.values()) if isinstance(pages, dict) else []


def _curated_commons_candidates(search_term: str, timeout: int) -> list[dict[str, Any]]:
    """Fetch current metadata for curated file titles; never bypass licence checks."""
    key = _normalise_location(search_term)
    titles = CURATED_COMMONS_FILE_TITLES.get(key, ())
    if not titles:
        return []
    params = urlencode({
        "action": "query", "titles": "|".join(f"File:{title}" for title in titles),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1440,
        "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|UsageTerms|Credit",
        "format": "json",
    })
    payload = _get_json(f"{WIKIMEDIA_API}?{params}", timeout=timeout)
    pages = (payload.get("query") or {}).get("pages") or {}
    return list(pages.values()) if isinstance(pages, dict) else []


def _normalise_file_title(title: str) -> str:
    """Normalise a Commons file title for stable preference ordering."""
    cleaned = re.sub(r"^\s*file\s*:\s*", "", str(title or ""), flags=re.IGNORECASE)
    return _normalise_location(cleaned)


def find_commons_photo_candidates(
    search_term: str, timeout: int = 7, max_candidates: int = 3, *,
    skip_curated: bool = False, include_alternates: bool = False,
) -> list[dict[str, str]]:
    """Return reusable Commons photos for one landmark.

    A manually reviewed exact-title catalogue is preferred. By default, a
    curated alias returns its single verified entry (the hero-image path).
    ``include_alternates=True`` keeps that curated entry first and then adds
    strict title-matched Commons results for a small photo gallery. All image
    bytes are still downloaded and validated by the photo-cache layer. Generic
    one-word queries are rejected to prevent unrelated image matches.
    """
    search_term = str(search_term or "").strip()
    wanted = _image_title_tokens(search_term)
    if not wanted:
        return []
    if len(wanted) == 1 and wanted.issubset(_GENERIC_IMAGE_TOKENS):
        return []
    max_candidates = max(1, min(int(max_candidates), 12))

    curated_seed: list[dict[str, str]] = []
    if not skip_curated:
        curated = curated_photo_candidates(search_term)
        # An exact alias in the manually reviewed catalogue is an explicit
        # subject match. Do not re-apply filename-token matching here: some
        # perfectly relevant Commons files have short titles (for example,
        # "Charminar-front.jpg") that omit the city name.
        curated = [
            item for item in curated
            if item.get("curated") == "true"
            and is_reusable_commons_license(item.get("license", ""))
            and is_allowed_commons_image_url(item.get("image_url", ""))
            and item.get("artist") and item.get("source_url") and item.get("license_url")
        ]
        if curated and not include_alternates:
            return curated[:max_candidates]
        curated_seed = curated[:max_candidates]
        # A complete, hand-reviewed gallery is already better than a second
        # network search. Avoid making the visible result depend on the search
        # API when three reusable, attributed files are already available.
        if include_alternates and len(curated_seed) >= min(3, max_candidates):
            return curated_seed[:max_candidates]

    key = _normalise_location(search_term)
    preferred_titles = () if skip_curated else CURATED_COMMONS_FILE_TITLES.get(key, ())
    preferred_order = {_normalise_file_title(title): index for index, title in enumerate(preferred_titles)}
    collected: list[tuple[tuple[int, int], dict[str, str]]] = [
        ((2, 10_000_000 - index), dict(item)) for index, item in enumerate(curated_seed)
    ]
    seen_urls: set[str] = {str(item.get("image_url", "")) for item in curated_seed}
    if len(collected) >= max_candidates:
        return [candidate for _score, candidate in collected[:max_candidates]]

    def add_pages(pages: list[dict[str, Any]], curated: bool = False) -> None:
        candidates = _build_photo_candidates(search_term, pages)
        if curated and preferred_order:
            candidates.sort(
                key=lambda item: (
                    preferred_order.get(_normalise_file_title(item[1].get("title", "")), len(preferred_order) + 1),
                    -item[0][1],
                )
            )
        else:
            candidates.sort(key=lambda item: item[0], reverse=True)
        for score, candidate in candidates:
            image_url = str(candidate.get("image_url") or "")
            if not image_url or image_url in seen_urls:
                continue
            seen_urls.add(image_url)
            collected.append((score, candidate))
            if len(collected) >= max_candidates:
                return

    if preferred_titles:
        try:
            add_pages(_curated_commons_candidates(search_term, timeout), curated=True)
        except Exception:
            pass

    # Fill any remaining slots with strict title search, then broader search.
    for exact_phrase in (True, False):
        if len(collected) >= max_candidates:
            break
        try:
            add_pages(_commons_candidates(search_term, timeout, exact_phrase), curated=False)
        except Exception:
            continue

    return [candidate for _score, candidate in collected[:max_candidates]]


def find_commons_photo(search_term: str, timeout: int = 7) -> dict[str, str] | None:
    """Compatibility wrapper returning the highest-ranked reusable Commons photo."""
    candidates = find_commons_photo_candidates(search_term, timeout=timeout, max_candidates=1)
    return candidates[0] if candidates else None


def _build_photo_candidates(search_term: str, pages: list[dict[str, Any]]) -> list[tuple[tuple[int, int], dict[str, str]]]:
    candidates: list[tuple[tuple[int, int], dict[str, str]]] = []
    for page in pages:
        title = _plain_text(page.get("title"))
        relevance = score_commons_title_relevance(search_term, title)
        if relevance <= 0:
            continue
        info_list = page.get("imageinfo") or []
        if not info_list:
            continue
        info = info_list[0]
        try:
            width, height = int(info.get("width", 0)), int(info.get("height", 0))
        except (TypeError, ValueError):
            continue
        # Accept portrait and square landmark photographs as well as landscapes.
        # Streamlit card styling crops consistently with object-fit: cover.
        if width < 420 or height < 300 or width * height < 280_000:
            continue
        ratio = width / max(height, 1)
        if ratio < 0.62 or ratio > 3.25:
            continue
        meta = info.get("extmetadata") or {}
        license_name = _metadata_value(meta, "LicenseShortName")
        if not is_reusable_commons_license(license_name):
            continue
        artist = _metadata_value(meta, "Artist") or _metadata_value(meta, "Credit")
        if "cc by" in license_name.casefold() and not artist:
            continue
        image_url = info.get("thumburl") or info.get("url")
        source_url = info.get("descriptionurl")
        if not image_url or not source_url:
            continue
        quality = min(width * height, 8_000_000)
        result = {
            "image_url": str(image_url), "source_url": str(source_url),
            "license": license_name, "license_url": _metadata_value(meta, "LicenseUrl"),
            "artist": artist or "Wikimedia Commons contributor",
            "title": title, "subject": search_term,
            "width": str(width), "height": str(height),
        }
        candidates.append(((int(relevance * 100), quality), result))
    return candidates


def is_allowed_commons_image_url(image_url: str) -> bool:
    """Accept HTTPS image URLs only from Wikimedia's official thumbnail/upload hosts."""
    parsed = urlparse(str(image_url or ""))
    return (
        parsed.scheme.casefold() == "https"
        and parsed.hostname is not None
        and parsed.hostname.casefold() in {"upload.wikimedia.org", "thumb.wikimedia.org"}
        and parsed.port in (None, 443)
        and not parsed.username and not parsed.password
    )


def fetch_commons_image(image_url: str, timeout: int = 9, max_bytes: int = 12_000_000) -> bytes | None:
    """Download a Commons thumbnail with one transient retry and strict validation."""
    if not is_allowed_commons_image_url(image_url):
        return None
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "image/jpeg,image/png,image/webp,*/*;q=0.4",
    }
    for attempt in range(2):
        request = Request(image_url, headers=headers)
        try:
            with urlopen(request, timeout=timeout) as response:
                # Validate the final host too: the initial URL may have redirected.
                if not is_allowed_commons_image_url(response.geturl()):
                    return None
                content_type = str(response.headers.get("Content-Type", "")).split(";", 1)[0].strip().casefold()
                if content_type and not content_type.startswith("image/"):
                    return None
                payload = response.read(max_bytes + 1)
            break
        except HTTPError as exc:
            if attempt == 0 and exc.code in {429, 503}:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    delay = min(float(retry_after), 2.0) if retry_after else 1.0
                except (TypeError, ValueError):
                    delay = 1.0
                import time
                time.sleep(max(0.25, delay))
                continue
            return None
        except (URLError, TimeoutError, OSError, ValueError):
            return None
    else:
        return None

    if not payload or len(payload) > max_bytes:
        return None
    # Basic file-signature validation. Do not pass HTML/AVIF error payloads to Streamlit.
    valid_signature = (
        payload.startswith(b"\xff\xd8\xff")
        or payload.startswith(b"\x89PNG\r\n\x1a\n")
        or (payload[:4] == b"RIFF" and payload[8:12] == b"WEBP")
    )
    return payload if valid_signature else None

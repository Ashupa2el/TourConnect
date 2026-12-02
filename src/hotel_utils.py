"""Hotel-data display helpers for mixed-source accommodation listings."""
from __future__ import annotations

import pandas as pd

# Booking.com accommodation type IDs from the official property metadata:
# https://developers.booking.com/connectivity/docs/property-api/property-api-meta-endpoint
BOOKING_PROPERTY_TYPE_CODES: dict[int, str] = {
    201: "Apartment",
    203: "Hostel",
    204: "Hotel",
    205: "Motel",
    206: "Resort",
    208: "Bed and Breakfast",
    209: "Ryokan",
    210: "Guest Farm",
    212: "Holiday Park",
    213: "Villa",
    214: "Campground",
    215: "Cruise",
    216: "Pension / Guest House",
    218: "Inn",
    219: "Aparthotel",
    220: "Holiday Home",
    221: "Lodge",
    222: "Homestay",
    223: "Country House",
    224: "Tent",
    225: "Capsule Hotel",
    226: "Love Hotel",
    227: "Riad",
    228: "Chalet",
    231: "Japanese-Style Business Hotel",
    235: "Student Accommodation",
}
_TEXT_TYPE_ALIASES = {
    "bed_and_breakfast": "Bed and Breakfast",
    "guest_house": "Guest House",
    "farm_holiday": "Farm Stay",
    "holiday_home": "Holiday Home",
    "holiday_park": "Holiday Park",
    "country_house": "Country House",
}


def prepare_hotel_display_types(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with readable property types and retained source codes.

    The raw `Property_Type` is preserved in `Property_Type_Original` once.
    Booking.com numeric type codes are decoded to readable labels while the
    integer code remains available in `Property_Type_Code`.
    """
    result = frame.copy()
    if "Property_Type" not in result.columns:
        return result

    if "Property_Type_Original" not in result.columns:
        result["Property_Type_Original"] = result["Property_Type"]

    raw_display = result["Property_Type"].astype("string").str.strip()
    raw_original = result["Property_Type_Original"].astype("string").str.strip()
    platform = result.get(
        "Source_Platform", pd.Series("", index=result.index, dtype="string")
    ).fillna("").astype("string").str.casefold()
    booking_mask = platform.eq("booking.com")

    if "Property_Type_Code" in result.columns:
        codes = pd.to_numeric(result["Property_Type_Code"], errors="coerce")
    else:
        codes = pd.to_numeric(raw_original.where(booking_mask), errors="coerce")
    result["Property_Type_Code"] = codes.astype("Int64")

    decoded = raw_display.astype(object).copy()
    for index in result.index[booking_mask & codes.notna()]:
        code = int(codes.loc[index])
        decoded.loc[index] = BOOKING_PROPERTY_TYPE_CODES.get(
            code, f"Other (Booking type {code})"
        )

    for index, value in decoded.items():
        if isinstance(value, str):
            key = value.strip().casefold()
            if key in _TEXT_TYPE_ALIASES:
                decoded.loc[index] = _TEXT_TYPE_ALIASES[key]
            elif "_" in value:
                decoded.loc[index] = value.replace("_", " ").title()

    result["Property_Type"] = decoded
    return result

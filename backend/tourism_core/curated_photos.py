"""Manually reviewed, reusable destination photographs for India Tourism Explorer.

Each entry points to a Wikimedia Commons thumbnail and keeps the file page,
creator and licence together. Images are downloaded on demand, validated, and
cached outside the project folder in the user's OS cache. If the network or
source is unavailable, the UI uses its designed fallback rather than a broken
image icon.

The source pages, authors and licences were reviewed on 2 December 2026.
"""
from __future__ import annotations

import re
import unicodedata
from copy import deepcopy

COMMONS_LICENSES = {
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}

# Keep URLs at 960px: suitable for responsive hero/card use without pulling
# multi-megabyte originals on every first visit.
CURATED_PHOTOS: dict[str, dict[str, str]] = {
    "india_gate": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/12/India_Gate_New_Delhi.jpg/960px-India_Gate_New_Delhi.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:India_Gate_New_Delhi.jpg",
        "license": "CC BY-SA 3.0", "license_url": COMMONS_LICENSES["CC BY-SA 3.0"],
        "artist": "Shajankumar", "title": "File:India Gate New Delhi.jpg",
        "subject": "India Gate, New Delhi", "width": "960", "height": "720",
    },
    "taj_mahal": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8d/Taj_Mahal_-_Agra%2C_India.jpg/960px-Taj_Mahal_-_Agra%2C_India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Taj_Mahal_-_Agra,_India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Siva301in", "title": "File:Taj Mahal - Agra, India.jpg",
        "subject": "Taj Mahal, Agra", "width": "960", "height": "822",
    },
    "charminar": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/af/Charminar-front.jpg/960px-Charminar-front.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Charminar-front.jpg",
        "license": "CC BY-SA 3.0", "license_url": COMMONS_LICENSES["CC BY-SA 3.0"],
        "artist": "Rishi Gupta", "title": "File:Charminar-front.jpg",
        "subject": "Charminar, Hyderabad", "width": "960", "height": "1280",
    },
    "basilica_bom_jesus": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/77/Basilica_of_Bom_Jesus%2C_Goa.JPG/960px-Basilica_of_Bom_Jesus%2C_Goa.JPG",
        "source_url": "https://commons.wikimedia.org/wiki/File:Basilica_of_Bom_Jesus,_Goa.JPG",
        "license": "CC BY-SA 3.0", "license_url": COMMONS_LICENSES["CC BY-SA 3.0"],
        "artist": "Kaustav.piku", "title": "File:Basilica of Bom Jesus, Goa.JPG",
        "subject": "Basilica of Bom Jesus, Goa", "width": "960", "height": "720",
    },
    "gateway_of_india": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b0/The_Gateway_of_India%2C_Mumbai%2C_Maharashtra%2C_India.jpg/960px-The_Gateway_of_India%2C_Mumbai%2C_Maharashtra%2C_India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:The_Gateway_of_India,_Mumbai,_Maharashtra,_India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Craftofolio.media", "title": "File:The Gateway of India, Mumbai, Maharashtra, India.jpg",
        "subject": "Gateway of India, Mumbai", "width": "960", "height": "960",
    },
    "victoria_memorial": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/48/Victoria_Memorial%2C_Kolkata_India.jpg/960px-Victoria_Memorial%2C_Kolkata_India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Victoria_Memorial,_Kolkata_India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Durga014", "title": "File:Victoria Memorial, Kolkata India.jpg",
        "subject": "Victoria Memorial, Kolkata", "width": "960", "height": "1280",
    },
    "hawa_mahal": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/36/Hawa_Mahal%2C_Jaipur%2C_Rajasthan%2C_India_in_2026.jpg/960px-Hawa_Mahal%2C_Jaipur%2C_Rajasthan%2C_India_in_2026.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Hawa_Mahal,_Jaipur,_Rajasthan,_India_in_2026.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Donvikro", "title": "File:Hawa Mahal, Jaipur, Rajasthan, India in 2026.jpg",
        "subject": "Hawa Mahal, Jaipur", "width": "960", "height": "640",
    },
    "vidhana_soudha": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/01/Vidhana_Soudha%2C_Bengaluru.jpg/960px-Vidhana_Soudha%2C_Bengaluru.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Vidhana_Soudha,_Bengaluru.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Quantumtunneling", "title": "File:Vidhana Soudha, Bengaluru.jpg",
        "subject": "Vidhana Soudha, Bengaluru", "width": "960", "height": "640",
    },
    "lake_pichola": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/dd/Lake_Pichola_Udaipur_India.jpg/960px-Lake_Pichola_Udaipur_India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Lake_Pichola_Udaipur_India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Anshulmahoba", "title": "File:Lake Pichola Udaipur India.jpg",
        "subject": "Lake Pichola, Udaipur", "width": "960", "height": "640",
    },
    "baratang_limestone_caves": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/80/Lime_Stone_Caves%2C_Baratang_Island%2C_Andaman_%2C_India.JPG/960px-Lime_Stone_Caves%2C_Baratang_Island%2C_Andaman_%2C_India.JPG",
        "source_url": "https://commons.wikimedia.org/wiki/File:Lime_Stone_Caves,_Baratang_Island,_Andaman_,_India.JPG",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Harvinder Chandigarh", "title": "File:Lime Stone Caves, Baratang Island, Andaman, India.JPG",
        "subject": "Limestone Caves, Baratang Island", "width": "960", "height": "640",
    },
    "golden_temple": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/13/The_Golden_Temple_in_Amritsar.jpg/960px-The_Golden_Temple_in_Amritsar.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:The_Golden_Temple_in_Amritsar.jpg",
        "license": "CC0 1.0", "license_url": COMMONS_LICENSES["CC0 1.0"],
        "artist": "BENNY GROSS.1", "title": "File:The Golden Temple in Amritsar.jpg",
        "subject": "Golden Temple, Amritsar", "width": "960", "height": "540",
    },
    "pangong_tso": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f6/The_Pangong_tso%2C_Ladakh.jpg/960px-The_Pangong_tso%2C_Ladakh.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:The_Pangong_tso,_Ladakh.jpg",
        "license": "CC BY 4.0", "license_url": COMMONS_LICENSES["CC BY 4.0"],
        "artist": "Puroja", "title": "File:The Pangong tso, Ladakh.jpg",
        "subject": "Pangong Tso, Ladakh", "width": "960", "height": "720",
    },
    "rk_beach": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0e/RK_Beach_Vizag.jpg/960px-RK_Beach_Vizag.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:RK_Beach_Vizag.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Ganesh boddu", "title": "File:RK Beach Vizag.jpg",
        "subject": "RK Beach, Visakhapatnam", "width": "960", "height": "540",
    },
    "rann_of_kutch": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b2/The_rann_of_kutch.jpg/960px-The_rann_of_kutch.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:The_rann_of_kutch.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Ranjith Kumar Inbasekaran", "title": "File:The rann of kutch.jpg",
        "subject": "Rann of Kutch, Gujarat", "width": "960", "height": "640",
    },
    "radhanagar_beach": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/20/Radhanagar_Beach.jpg/960px-Radhanagar_Beach.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Radhanagar_Beach.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Pinaki HK Ghosh", "title": "File:Radhanagar Beach.jpg",
        "subject": "Radhanagar Beach, Swaraj Dweep", "width": "960", "height": "540",
    },
    # Three manually reviewed photographs in the Sabarmati Ashram Commons
    # category. All three file pages show CC BY-SA 4.0 and named authors.
    "sabarmati_ashram_dsc001": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/32/Sabarmati_Ashram_-_Ahmedabad_-_Gujarat_-_DSC001.jpg/960px-Sabarmati_Ashram_-_Ahmedabad_-_Gujarat_-_DSC001.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Sabarmati_Ashram_-_Ahmedabad_-_Gujarat_-_DSC001.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Snehrashmi", "title": "File:Sabarmati Ashram - Ahmedabad - Gujarat - DSC001.jpg",
        "subject": "Sabarmati Ashram courtyard and residence, Ahmedabad", "width": "960", "height": "640",
    },
    "sabarmati_ashram_gandhi_home": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/94/Sabarmati_Ashram_-_Gandhi%27s_home.jpg/960px-Sabarmati_Ashram_-_Gandhi%27s_home.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Sabarmati_Ashram_-_Gandhi%27s_home.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Sanjunath S", "title": "File:Sabarmati Ashram - Gandhi's home.jpg",
        "subject": "Gandhi's home at Sabarmati Ashram", "width": "960", "height": "641",
    },
    "sabarmati_ashram_symmetry": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5e/Sabarmati_Ashram_%2C_Ahmedabad.jpg/960px-Sabarmati_Ashram_%2C_Ahmedabad.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Sabarmati_Ashram_%2C_Ahmedabad.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "M naveed 01", "title": "File:Sabarmati Ashram, Ahmedabad.jpg",
        "subject": "Sabarmati Ashram architecture, Ahmedabad", "width": "960", "height": "1280",
    },

    # Papikondalu / Papi Hills — three individually verified Commons images.
    "papikondalu_hills_geetha": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2b/Papikondalu-Andhra_Pradesh-India.jpg/960px-Papikondalu-Andhra_Pradesh-India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Papikondalu-Andhra_Pradesh-India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Geetha Grandhe", "title": "File:Papikondalu-Andhra Pradesh-India.jpg",
        "subject": "Papikondalu hills and Godavari River, Andhra Pradesh", "width": "2560", "height": "1920",
    },
    "papikondalu_view_pranayraj": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c0/Papikondalu_view_40.JPG/960px-Papikondalu_view_40.JPG",
        "source_url": "https://commons.wikimedia.org/wiki/File:Papikondalu_view_40.JPG",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Pranayraj1985", "title": "File:Papikondalu view 40.JPG",
        "subject": "Papikondalu hill and river landscape, Andhra Pradesh", "width": "4608", "height": "3456",
    },
    "papikondalu_godavari_pavan": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e3/Papikondalu_%26_Godavari_19.jpg/960px-Papikondalu_%26_Godavari_19.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Papikondalu_%26_Godavari_19.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Pavan santhosh.s", "title": "File:Papikondalu & Godavari 19.jpg",
        "subject": "Papikondalu hills and Godavari River boat, Andhra Pradesh", "width": "4208", "height": "3120",
    },

    # Cubbon Park, Bengaluru — three separate views of the park.
    "cubbon_park_tree_path": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/Cubbon_Park-Bangalore.jpg/960px-Cubbon_Park-Bangalore.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Cubbon_Park-Bangalore.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Anshulmahoba", "title": "File:Cubbon Park-Bangalore.jpg",
        "subject": "Tree-lined path at Cubbon Park, Bengaluru", "width": "5184", "height": "3456",
    },
    "cubbon_park_greenery": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/15/Cubbon_Park.jpg/960px-Cubbon_Park.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Cubbon_Park.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Vasudev T.R.", "title": "File:Cubbon Park.jpg",
        "subject": "Scenes from Cubbon Park, Bengaluru", "width": "4160", "height": "3120",
    },
    "cubbon_park_gazebo": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d1/Cubbon_Park_Bengaluru_Karnataka_India_1.jpg/960px-Cubbon_Park_Bengaluru_Karnataka_India_1.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Cubbon_Park_Bengaluru_Karnataka_India_1.jpg",
        "license": "CC BY 4.0", "license_url": COMMONS_LICENSES["CC BY 4.0"],
        "artist": "N. Vivekananthamoorthy", "title": "File:Cubbon Park Bengaluru Karnataka India 1.jpg",
        "subject": "Cubbon Park, Bengaluru, Karnataka", "width": "6430", "height": "2488",
    },

    # Jog Falls, Karnataka — three verified waterfall photographs.
    "jog_falls_monsoon_jishnu": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/Jog_falls%2C_Karnataka.jpg/960px-Jog_falls%2C_Karnataka.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Jog_falls,_Karnataka.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Jishnu.sen", "title": "File:Jog falls, Karnataka.jpg",
        "subject": "Jog Falls during monsoon, Karnataka", "width": "4928", "height": "3264",
    },
    "jog_falls_nomratasaha": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/30/Jog_Falls_Karnataka.jpg/960px-Jog_Falls_Karnataka.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Jog_Falls_Karnataka.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Nomratasaha", "title": "File:Jog Falls Karnataka.jpg",
        "subject": "Jog Falls, Karnataka", "width": "1440", "height": "1080",
    },
    "jog_falls_naveen": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3c/Jog_Falls%2C_Karnataka%2C_India.jpg/960px-Jog_Falls%2C_Karnataka%2C_India.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Jog_Falls,_Karnataka,_India.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Naveen R Gowda", "title": "File:Jog Falls, Karnataka, India.jpg",
        "subject": "Jog Falls, Sharavati River, Karnataka", "width": "4008", "height": "5344",
    },

    # Abbey Falls, Madikeri — three independently attributed Commons photos.
    "abbey_falls_prajwal": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d1/Abbey_Falls%2C_Madikeri.jpg/960px-Abbey_Falls%2C_Madikeri.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Abbey_Falls,_Madikeri.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Prajwal HM", "title": "File:Abbey Falls, Madikeri.jpg",
        "subject": "Abbey Falls, Madikeri, Karnataka", "width": "4272", "height": "2848",
    },
    "abbey_falls_shanmugam": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/24/Abbey_falls_-_Madikeri.jpg/960px-Abbey_falls_-_Madikeri.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Abbey_falls_-_Madikeri.jpg",
        "license": "CC BY-SA 3.0", "license_url": COMMONS_LICENSES["CC BY-SA 3.0"],
        "artist": "Shanmugamp7", "title": "File:Abbey falls - Madikeri.jpg",
        "subject": "Abbey Falls, Madikeri, Karnataka", "width": "5184", "height": "3456",
    },
    "abbey_falls_nikhil": {
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0f/Abbey_Falls_Madikeri.jpg/960px-Abbey_Falls_Madikeri.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:Abbey_Falls_Madikeri.jpg",
        "license": "CC BY-SA 4.0", "license_url": COMMONS_LICENSES["CC BY-SA 4.0"],
        "artist": "Nikhil$051994", "title": "File:Abbey Falls Madikeri.jpg",
        "subject": "Abbey Falls, Madikeri, Karnataka", "width": "3328", "height": "1872",
    },

}

# Aliases are deliberately explicit: a broad city-name resemblance is not
# enough to associate a photograph with a landmark.
PHOTO_ALIASES = {
    "india gate": "india_gate", "india gate delhi": "india_gate", "india gate new delhi": "india_gate",
    "taj mahal": "taj_mahal", "taj mahal agra": "taj_mahal",
    "charminar": "charminar", "charminar hyderabad": "charminar",
    "basilica of bom jesus": "basilica_bom_jesus", "basilica of bom jesus goa": "basilica_bom_jesus",
    "gateway of india": "gateway_of_india", "gateway of india mumbai": "gateway_of_india",
    "victoria memorial": "victoria_memorial", "victoria memorial kolkata": "victoria_memorial",
    "hawa mahal": "hawa_mahal", "hawa mahal jaipur": "hawa_mahal",
    "vidhana soudha": "vidhana_soudha", "vidhana soudha bengaluru": "vidhana_soudha",
    "lake pichola": "lake_pichola", "lake pichola udaipur": "lake_pichola",
    "limestone caves": "baratang_limestone_caves", "limestone caves baratang island": "baratang_limestone_caves",
    "lime stone caves baratang island": "baratang_limestone_caves",
    "golden temple": "golden_temple", "golden temple amritsar": "golden_temple",
    "pangong tso": "pangong_tso", "pangong tso ladakh": "pangong_tso",
    "rk beach": "rk_beach", "rk beach vizag": "rk_beach", "ramakrishna beach": "rk_beach",
    "ramakrishna mission beach": "rk_beach",
    "rann of kutch": "rann_of_kutch", "great rann of kutch": "rann_of_kutch",
    "radhanagar beach": "radhanagar_beach", "radhanagar beach havelock island": "radhanagar_beach",
}

# Multi-photo entries are deliberately limited to attractions with manually
# reviewed, distinct file pages and complete attribution metadata.
PHOTO_GALLERY_ALIASES = {
    "sabarmati ashram": (
        "sabarmati_ashram_dsc001",
        "sabarmati_ashram_gandhi_home",
        "sabarmati_ashram_symmetry",
    ),
    "sabarmati ashram ahmedabad": (
        "sabarmati_ashram_dsc001",
        "sabarmati_ashram_gandhi_home",
        "sabarmati_ashram_symmetry",
    ),
    # Recommendation names and the exact location-qualified variants emitted
    # by destination_catalog.attraction_photo_query_variants().
    "papikondalu": (
        "papikondalu_hills_geetha",
        "papikondalu_view_pranayraj",
        "papikondalu_godavari_pavan",
    ),
    "papi kondalu": (
        "papikondalu_hills_geetha",
        "papikondalu_view_pranayraj",
        "papikondalu_godavari_pavan",
    ),
    "papikondalu rajahmundry": (
        "papikondalu_hills_geetha",
        "papikondalu_view_pranayraj",
        "papikondalu_godavari_pavan",
    ),
    "papikondalu rajahmundry andhra pradesh": (
        "papikondalu_hills_geetha",
        "papikondalu_view_pranayraj",
        "papikondalu_godavari_pavan",
    ),
    "papikondalu andhra pradesh": (
        "papikondalu_hills_geetha",
        "papikondalu_view_pranayraj",
        "papikondalu_godavari_pavan",
    ),
    "cubbon park": (
        "cubbon_park_tree_path",
        "cubbon_park_greenery",
        "cubbon_park_gazebo",
    ),
    "cubbon park bengaluru": (
        "cubbon_park_tree_path",
        "cubbon_park_greenery",
        "cubbon_park_gazebo",
    ),
    "cubbon park bengaluru karnataka": (
        "cubbon_park_tree_path",
        "cubbon_park_greenery",
        "cubbon_park_gazebo",
    ),
    "cubbon park bangalore": (
        "cubbon_park_tree_path",
        "cubbon_park_greenery",
        "cubbon_park_gazebo",
    ),
    "cubbon park bangalore karnataka": (
        "cubbon_park_tree_path",
        "cubbon_park_greenery",
        "cubbon_park_gazebo",
    ),
    "jog falls": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "jog falls shivamogga": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "jog falls shivamogga karnataka": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "jog falls karnataka": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "jog falls shimoga": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "jog falls shimoga karnataka": (
        "jog_falls_monsoon_jishnu",
        "jog_falls_nomratasaha",
        "jog_falls_naveen",
    ),
    "abbey falls": (
        "abbey_falls_prajwal",
        "abbey_falls_shanmugam",
        "abbey_falls_nikhil",
    ),
    "abbey falls madikeri": (
        "abbey_falls_prajwal",
        "abbey_falls_shanmugam",
        "abbey_falls_nikhil",
    ),
    "abbey falls madikeri karnataka": (
        "abbey_falls_prajwal",
        "abbey_falls_shanmugam",
        "abbey_falls_nikhil",
    ),
    "abbey falls coorg": (
        "abbey_falls_prajwal",
        "abbey_falls_shanmugam",
        "abbey_falls_nikhil",
    ),
}


def _normalise(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def curated_photo_candidates(search_term: str) -> list[dict[str, str]]:
    """Return copied, attributed photos for an explicitly mapped landmark anchor."""
    key = _normalise(search_term)
    gallery_ids = PHOTO_GALLERY_ALIASES.get(key)
    if gallery_ids:
        photos = [deepcopy(CURATED_PHOTOS[photo_id]) for photo_id in gallery_ids]
        for photo in photos:
            photo["curated"] = "true"
        return photos

    photo_id = PHOTO_ALIASES.get(key)
    if not photo_id:
        return []
    photo = deepcopy(CURATED_PHOTOS[photo_id])
    photo["subject"] = str(search_term).strip() or photo["subject"]
    photo["curated"] = "true"
    return [photo]


def curated_photo_ids() -> set[str]:
    return set(CURATED_PHOTOS)

# Data sources and provenance

| Project file | Source | Purpose | Key caveat |
|---|---|---|---|
| `attractions_clean.csv` | [Top Indian Places to Visit repository](https://github.com/MAHESHPATIDAR2615/Travel-Dataset-Guide-to-India-s-Must-see-Places) | Attraction metadata and content-based recommendations | Third-party curated dataset; not an official exhaustive inventory |
| `hotels_master_cleaned.csv` — MakeMyTrip rows | [Kaggle MakeMyTrip hotel prices](https://www.kaggle.com/datasets/andrewgeorgeissac/hotel-price-data-of-cities-in-india-makemytrip) | Hotel browsing and limited price filtering | Snapshot, not live rates; 580 rows contain nightly price |
| `hotels_master_cleaned.csv` — Booking.com rows | [Kaggle Indian Hotels on Booking.com](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-bookingcom) | Hotel property information | Historical crawl snapshot; original source contained room-level repetition aggregated by property ID |
| `hotels_master_cleaned.csv` — Cleartrip rows | [Kaggle Indian Hotels on Cleartrip](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-cleartrip) | Hotel property information | Historical crawl snapshot; missing values preserved |
| `travel_services_clean.csv` | [Open Government Data Platform](https://data.gov.in/) tourism approved service-provider catalogue | Directory search for travel agents, tour operators and tourist transport providers | Supplied extract has a 2019 reference/update period; current activity is not verified |

The project preserves source platform and source identifiers where available. Possible cross-platform hotel duplicates are flagged for review rather than automatically deleted. Check original dataset licences and attribution conditions before publishing or redistributing data.


Booking.com property-type code decoding: numeric Booking.com accommodation type IDs are mapped to human-readable labels using the official [Booking.com property metadata documentation](https://developers.booking.com/connectivity/docs/property-api/property-api-meta-endpoint). The original raw value and numeric code are retained in `Property_Type_Original` and `Property_Type_Code`.

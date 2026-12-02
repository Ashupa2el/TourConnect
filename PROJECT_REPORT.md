# Project Synopsis — India Tourism Explorer

## Abstract
India Tourism Explorer is a Streamlit-based prototype that brings tourist attractions, hotel listings and travel-service provider records into one searchable interface. It uses a content-based recommendation technique to suggest attractions according to a tourist's selected interests and constraints. The project demonstrates data preparation, text feature extraction, similarity-based ranking and interactive application development.

## Problem statement
Tourists often need to consult separate directories to discover destinations, accommodation and travel service providers. This prototype demonstrates how multiple tourism-related datasets can be integrated into a single discovery platform, with ML-assisted attraction recommendations.

## Objectives
- Integrate attraction, hotel and travel-provider catalogues.
- Clean and standardize selected fields across the source datasets.
- Recommend attractions based on user interests and attraction characteristics.
- Provide a simple interface for searching and filtering hotels and travel providers.
- Demonstrate a reproducible ML workflow using Scikit-learn and Streamlit.

## Methodology
1. Load the supplied CSV/XLSX and prepared hotel master data.
2. Clean text values, standardize selected city/state spellings, convert numeric columns and preserve unresolved missing values.
3. Decode Booking.com accommodation type IDs to readable labels while preserving original source values and numeric codes.
4. Build text profiles from attraction names, locations, types, significance and best visit time.
5. Vectorize profiles with TF-IDF.
6. Convert the user's selected interests and keywords into a query vector.
7. Compute cosine similarity and rank attractions after applying location, time and entrance-fee constraints.
8. Display results and the supporting tourism directories in Streamlit.

## Why this algorithm?
Content-based filtering does not require a large history of user-item ratings. The supplied attraction dataset contains descriptive attributes but no user-item interaction matrix. TF-IDF and cosine similarity are therefore a suitable introductory technique for matching textual attraction characteristics to user preferences.

## Scope
The current prototype provides attraction recommendations and searchable hotel/provider directories. It is a discovery prototype, not a booking engine. It does not include user accounts, live APIs, room availability, transactions or route optimization.

## Evaluation
The recommender is checked using unit tests for result generation, city filtering, budget filtering, visit-time filtering and empty-query handling. Separate hotel-data tests verify Booking.com type-code decoding, source-value preservation and repeat-safe decoding. A labelled relevance dataset is not available, so classification accuracy, precision/recall or F1 are not claimed. A future evaluation can use manually judged relevance for a set of test user queries.

## Limitations
- Historical third-party data may be incomplete or stale.
- Hotel price is available only for MakeMyTrip records.
- Ratings come from different source platforms.
- Similar hotel names across platforms may identify the same property; potential matches are flagged for manual review.
- The travel-provider source has a 2019 reference period and is not live verified.

## Future enhancements
- Connect current official tourism and hotel information APIs where access and terms permit.
- Build a manually labelled relevance test set and evaluate recommendation quality.
- Add itinerary creation, map view and review sentiment features.
- Add user feedback and hybrid recommendations after sufficient interaction data becomes available.

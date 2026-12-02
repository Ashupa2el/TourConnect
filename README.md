# India Tourism Explorer — ML Project

A beginner-friendly, India-focused tourism platform prototype built with **Python, Pandas, Scikit-learn and Streamlit**.

It combines three searchable directories:
1. Tourist attractions
2. Hotels
3. Tourism and travel service providers

The ML feature recommends tourist attractions with **TF-IDF Vectorization + Cosine Similarity** (content-based filtering).

## 1. Features

- Overview dashboard with dataset counts and category charts.
- Attraction recommender based on interest, attraction type, keywords, state/city, preferred visit time and entrance-fee budget.
- Hotel search by name, location, source platform and available rating/price fields.
- Travel-provider search by state, city, provider category and keyword.
- CSV export for filtered hotel/provider records and generated attraction recommendations.
- Data-quality notes and dataset source disclosures.

## 2. Project structure

```text
India_Tourism_ML_Project/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── attractions_clean.csv
│   ├── hotels_master_cleaned.csv
│   ├── travel_services_clean.csv
│   └── DATA_QUALITY_REPORT.txt
├── src/
│   ├── __init__.py
│   ├── recommender.py
│   └── hotel_utils.py
└── tests/
    ├── test_recommender.py
    └── test_hotel_utils.py
```

## 3. Run on Windows

Open **PowerShell** in the extracted project folder and run these commands one at a time:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`. Open it in your browser.

The commands above avoid PowerShell activation-policy problems. Keep the terminal open while presenting the app.

## 4. Run tests

In PowerShell, from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 5. How the ML recommender works

### Content profiles

Each attraction is represented using these text fields:
- Attraction name
- City and state
- Attraction type
- Significance/category
- Best time to visit

### TF-IDF

`TfidfVectorizer` converts attraction text into weighted numerical vectors. Common words receive less weight, while more informative words receive relatively greater weight.

### User preference vector

The selected interests, preferred attraction types, optional keywords and optional visit-time preference are transformed with the same vectorizer.

### Cosine similarity

Cosine similarity compares the user preference vector with each attraction vector. Higher scores indicate greater text similarity. The app applies selected state, city, visit-time and budget constraints, then ranks eligible attractions by similarity.

**Important:** The similarity score is not a probability, classifier confidence or accuracy. This is an information-retrieval/content-based recommender; there is no labelled target variable in the supplied data from which to calculate classification accuracy.

## 6. Dataset summary and limitations

| Dataset | Rows | Intended use |
|---|---:|---|
| Attractions | 323 | ML recommendation and discovery |
| Hotels | 7,645 | Search and filtering |
| Travel services | 984 | Provider directory |

The row counts refer to the cleaned project files. Booking.com property-type numeric IDs are decoded to human-readable categories; the raw values and numeric codes are retained in the hotel master CSV.

- Attractions originate from a third-party curated dataset. They are not a complete official national inventory. Two duplicate attraction/city pairs were consolidated; conflicting numerical values were left missing.
- Hotels combine MakeMyTrip (580), Booking.com (2,065) and Cleartrip (5,000) source-level property records. The Booking.com source originally contained room-level repetition; it was aggregated by property ID. Cross-platform possible duplicates are flagged for review, not deleted.
- Nightly prices exist only for the 580 MakeMyTrip rows. Hotel ratings come from different platforms, so the rating source is retained.
- Travel service records originate from a government tourism-provider catalogue with a 2019 reference period. Current operation and contact details are not independently verified.
- Missing values have not been filled with fabricated information. Source snapshots are historical, not live availability/pricing.
- This prototype does not perform real bookings, payments or live verification.

See `data/DATA_QUALITY_REPORT.txt` for the preparation notes.

## 7. Presentation and submission documents

The `docs/` folder contains the final presentation and supporting documents:

- `India_Tourism_Explorer_Presentation.pptx` — 12-slide presentation deck.
- `India_Tourism_Explorer_Project_Report.docx` — detailed project report.
- `India_Tourism_Explorer_Presenter_and_Viva_Guide.docx` — speaker notes, demo flow and viva questions.
- `FINAL_PRESENTATION_CHECKLIST.md` — last-minute demo and presentation checklist.

Suggested presentation flow: problem, objectives, architecture, datasets, preprocessing, content-based recommendation, TF-IDF, cosine similarity, live interface, testing, limitations and future scope.

## 8. Dataset sources

- Attractions: [Top Indian Places to Visit — source repository](https://github.com/MAHESHPATIDAR2615/Travel-Dataset-Guide-to-India-s-Must-see-Places)
- MakeMyTrip: [Hotel Price Data of Cities in India](https://www.kaggle.com/datasets/andrewgeorgeissac/hotel-price-data-of-cities-in-india-makemytrip)
- Booking.com: [Indian Hotels on Booking.com](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-bookingcom)
- Cleartrip: [Indian Hotels on Cleartrip](https://www.kaggle.com/datasets/PromptCloudHQ/indian-hotels-on-cleartrip)
- Travel service providers: [Open Government Data Platform](https://data.gov.in/)

Check original dataset licences and attribution requirements before publishing or redistributing the datasets.

### Hotel property-type labels

Booking.com numeric accommodation type IDs are decoded to readable labels in the cleaned hotel file. The raw source value is preserved in `Property_Type_Original`, and numeric Booking.com IDs are preserved in `Property_Type_Code`. The mapping follows Booking.com's official property metadata.

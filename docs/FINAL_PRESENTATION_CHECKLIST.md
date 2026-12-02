# Final Presentation Checklist — India Tourism Explorer

## Before the presentation

- [ ] Open the project folder and make sure `.venv` exists (create/install it only if this is a fresh computer).
- [ ] Start the app from PowerShell:

  ```powershell
  .\.venv\Scripts\python.exe -m streamlit run app.py
  ```

- [ ] Keep the terminal open while presenting.
- [ ] Open `http://localhost:8501` in the browser.
- [ ] Run the test suite once:

  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```

- [ ] Open the 12-slide deck in `docs/` and check that it opens correctly.
- [ ] Keep the project report and Presenter & Viva Guide ready.

## Recommended live demonstration (3–4 minutes)

1. **Overview:** show the three dataset counts and category/source charts.
2. **Discover with ML:** select one or two interests, add a state or budget constraint, click Recommend attractions, and explain how the list is ranked.
3. **Explain one result:** the content-match percentage is cosine similarity, not prediction probability or model accuracy.
4. **Hotels:** filter by state/city and source. Explain that nightly prices are available only for the 580 MakeMyTrip listings in this dataset.
5. **Travel Services:** filter by state, city and provider category. Mention that the supplied government directory has a 2019 reference period and current operation is not independently verified.
6. **Project Info:** briefly show sources and limitations.

## Key facts to remember

- 323 cleaned attraction records.
- 7,645 hotel source-level listings: 580 MakeMyTrip, 2,065 Booking.com and 5,000 Cleartrip. These are listings, not a claim of 7,645 unique real-world properties.
- 984 travel-service provider records.
- The ML component is a content-based attraction recommender using TF-IDF and cosine similarity.
- Hotels and travel providers are searchable/filterable directories; they are not predicted by the ML model.
- No labelled relevance dataset is available, so do not claim classification accuracy, precision, recall or F1.
- Historical datasets do not provide live hotel prices, room availability, verified contact status or actual booking/payment.
- Ratings from different hotel platforms are source-specific and should not be treated as perfectly comparable.

## If something goes wrong during the demo

- Keep a screenshot of the working application available as a backup.
- If the browser shows an error, read the terminal traceback from the bottom upward and capture it. Do not close the terminal before saving the error.
- If the app stops, restart it with the command above.
- Do not run `run_windows.bat` again unless you need to recreate/install the environment or add dependencies.

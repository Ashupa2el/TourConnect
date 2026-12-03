"""Content-based attraction recommender using TF-IDF and cosine similarity."""
from __future__ import annotations

from typing import Iterable, Optional
import re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TEXT_COLUMNS = [
    "attraction_name",
    "city",
    "state",
    "attraction_type",
    "significance",
    "best_time_to_visit",
]


def _as_list(value: Optional[Iterable[str]]) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(item).strip() for item in value if str(item).strip()]


class AttractionRecommender:
    """Fit TF-IDF on attraction descriptions and rank by cosine similarity.

    Location, budget, and visit-time constraints are applied as transparent
    filters. Content relevance is ranked using cosine similarity; no ratings or
    synthetic labels are used to claim predictive accuracy.
    """

    def __init__(self, attractions: pd.DataFrame):
        required = {"attraction_name", "city", "state", "attraction_type", "significance"}
        missing = required - set(attractions.columns)
        if missing:
            raise ValueError(f"Attractions dataset is missing required columns: {sorted(missing)}")

        self.data = attractions.copy().reset_index(drop=True)
        for column in TEXT_COLUMNS:
            if column not in self.data.columns:
                self.data[column] = ""
            self.data[column] = self.data[column].fillna("").astype(str)

        self._documents = self.data[TEXT_COLUMNS].agg(" ".join, axis=1).map(self._normalise)
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=6000,
        )
        self._tfidf_matrix = self.vectorizer.fit_transform(self._documents)

    @staticmethod
    def _normalise(value: str) -> str:
        value = re.sub(r"[^a-zA-Z0-9\s]", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    def recommend(
        self,
        interests: Optional[Iterable[str]] = None,
        attraction_types: Optional[Iterable[str]] = None,
        keywords: str = "",
        preferred_time: str = "Any time",
        state: str = "Any state",
        city: str = "Any city",
        max_budget: Optional[float] = None,
        include_unknown_cost: bool = False,
        top_n: int = 5,
    ) -> pd.DataFrame:
        """Return top matches after applying user-selected constraints."""
        query_parts = _as_list(interests) + _as_list(attraction_types)
        if keywords.strip():
            query_parts.append(keywords.strip())
        if preferred_time and preferred_time != "Any time":
            query_parts.append(preferred_time)
        query = self._normalise(" ".join(query_parts))
        if not query:
            raise ValueError("Choose at least one interest or enter a keyword to get recommendations.")

        mask = pd.Series(True, index=self.data.index)
        if state and state != "Any state":
            mask &= self.data["state"].str.casefold().eq(state.casefold())
        if city and city != "Any city":
            mask &= self.data["city"].str.casefold().eq(city.casefold())

        if preferred_time and preferred_time != "Any time" and "best_time_to_visit" in self.data:
            visit_time = self.data["best_time_to_visit"].fillna("").astype(str).str.strip().str.casefold()
            mask &= visit_time.isin({preferred_time.casefold(), "all"})

        if max_budget is not None and "entrance_fee_inr" in self.data:
            fees = pd.to_numeric(self.data["entrance_fee_inr"], errors="coerce")
            if include_unknown_cost:
                mask &= fees.le(float(max_budget)) | fees.isna()
            else:
                mask &= fees.le(float(max_budget))

        candidate_indices = self.data.index[mask].tolist()
        if not candidate_indices:
            return self.data.iloc[[]].assign(similarity_score=pd.Series(dtype=float))

        query_vector = self.vectorizer.transform([query])
        scores = cosine_similarity(self._tfidf_matrix[candidate_indices], query_vector).ravel()
        result = self.data.loc[candidate_indices].copy()
        result["similarity_score"] = scores

        # Stable, explainable tie-break: Google rating where available.
        rating = pd.to_numeric(result.get("google_rating", pd.Series(index=result.index, dtype=float)), errors="coerce")
        result["_rating_tiebreak"] = rating.fillna(0)
        result = result.sort_values(
            ["similarity_score", "_rating_tiebreak"], ascending=[False, False]
        ).drop(columns=["_rating_tiebreak"])
        return result.head(max(1, int(top_n))).reset_index(drop=True)

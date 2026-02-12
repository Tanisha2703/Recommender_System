from pydantic import BaseModel
from typing import List, Optional

class SimilarMoviesRequest(BaseModel):
    movie_id: Optional[int] = None
    title: Optional[str] = None
    top_k: int = 10

class AnalyticsStatsResponse(BaseModel):
    top_rated_movies: List[dict]
    genre_distribution: dict

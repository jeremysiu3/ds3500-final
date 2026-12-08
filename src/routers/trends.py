import logging

from fastapi import APIRouter, HTTPException

from src import shared
from src.analysis.trends import REGION_COLUMNS, compute_trends
from src.models import TrendsResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/analysis/trends", response_model=TrendsResponse)
def get_trends(
    genre: str | None = None,
    platform: str | None = None,
    region: str = "global",
    start_year: int | None = None,
    end_year: int = 2016,
    window: int = 3,
):
    """Return yearly sales and a rolling average for the filtered games."""
    if region not in REGION_COLUMNS:
        raise HTTPException(status_code=400, detail=f"region must be one of: {list(REGION_COLUMNS)}")
    if window < 1 or window > 10:
        raise HTTPException(status_code=400, detail="window must be between 1 and 10.")
    if start_year is not None and start_year > end_year:
        raise HTTPException(status_code=400, detail="start_year must be less than or equal to end_year.")

    params = {
        "genre": genre,
        "platform": platform,
        "region": region,
        "start_year": start_year,
        "end_year": end_year,
        "window": window,
    }
    cached = shared.cache.get("trends", params)
    if cached is not None:
        return cached

    meta = shared.storage.get_meta()
    if genre is not None and genre not in meta["genres"]:
        raise HTTPException(status_code=400, detail=f"Unknown genre: {genre}")
    if platform is not None and platform not in meta["platforms"]:
        raise HTTPException(status_code=400, detail=f"Unknown platform: {platform}")

    df = shared.storage.get_filtered(genre=genre, platform=platform, start_year=start_year, end_year=end_year)
    response = compute_trends(df, region, window)
    shared.cache.set("trends", params, response)
    logger.info(f"Computed trends: params={params}, points={len(response['points'])}")
    return response

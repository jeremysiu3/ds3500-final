from fastapi import APIRouter, HTTPException

from src import shared
from src.analysis.regions import compute_regions

router = APIRouter(prefix="/analysis", tags=["Regional Mix"])


def parse_year(value, name):
    if value is None:
        return None
    try:
        year = int(value)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{name} must be an integer year.")
    if not 1 <= year <= 9999:
        raise HTTPException(status_code=400, detail=f"{name} must be between 1 and 9999.")
    return year


@router.get("/regions")
def regional_mix(group_by: str = "genre", start_year: str | None = None,
                 end_year: str = "2016"):
    """Return genre/platform shares for games released in the inclusive year range."""
    if group_by not in ("genre", "platform"):
        raise HTTPException(status_code=400, detail="group_by must be genre or platform.")
    start = parse_year(start_year, "start_year")
    end = parse_year(end_year, "end_year")
    if start is not None and start > end:
        raise HTTPException(status_code=400, detail="start_year must not exceed end_year.")

    params = {"group_by": group_by, "start_year": start, "end_year": end}
    cached = shared.cache.get("regions", params)
    if cached is not None:
        return cached
    df = shared.storage.get_filtered(start_year=start, end_year=end)
    result = compute_regions(df, group_by)
    shared.cache.set("regions", params, result)
    return result

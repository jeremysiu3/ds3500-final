"""API endpoint for publisher sales analysis."""

from fastapi import APIRouter, HTTPException

from src import shared
from src.analysis.publishers import analyze_publishers

router = APIRouter(prefix="/analysis", tags=["Publishers"])


@router.get("/publishers")
def get_publishers(
    top_n: int = 10,
    genre: str | None = None,
    start_year: int | None = None,
    end_year: int = 2016,
    publisher: str | None = None,
):
    if not 1 <= top_n <= 25:
        raise HTTPException(
            status_code=400,
            detail="top_n must be between 1 and 25.",
        )

    if start_year is not None and start_year > end_year:
        raise HTTPException(
            status_code=400,
            detail="start_year cannot be greater than end_year.",
        )

    meta = shared.storage.get_meta()

    if meta["min_year"] is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a CSV first.",
        )

    if genre is not None and genre not in meta["genres"]:
        raise HTTPException(status_code=400, detail="Unknown genre.")

    if publisher is not None and publisher not in meta["publishers"]:
        raise HTTPException(status_code=400, detail="Unknown publisher.")

    params = {
        "top_n": top_n,
        "genre": genre,
        "start_year": start_year,
        "end_year": end_year,
        "publisher": publisher,
    }

    cached = shared.cache.get("publishers", params)
    if cached is not None:
        return cached

    df = shared.storage.get_filtered(
        genre=genre,
        publisher=publisher,
        start_year=start_year,
        end_year=end_year,
    )

    result = analyze_publishers(
        df,
        top_n=top_n,
        publisher=publisher,
    )

    shared.cache.set("publishers", params, result)
    return result
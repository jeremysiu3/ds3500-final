
from fastapi import APIRouter, HTTPException, Query
from src import shared
from src.analysis.lifecycle import compute_lifecycle

router = APIRouter()


@router.get("/analysis/lifecycle")
def get_lifecycle(
    platforms: list[str] = Query(default=[]),
    region: str = "global"
):
    if not 1 <= len(platforms) <= 6:
        raise HTTPException(
            status_code=400,
            detail="Select between 1 and 6 platforms."
        )

    if region not in ["global", "na", "eu", "jp", "other"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid region."
        )

    platforms = sorted(set(platforms))

    params = {
        "platforms": platforms,
        "region": region
    }

    cached = shared.cache.get("lifecycle", params)

    if cached is not None:
        return cached

    available = shared.storage.get_meta()["platforms"]

    for platform in platforms:
        if platform not in available:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown platform: {platform}"
            )

    df = shared.storage.get_filtered(end_year=2016)
    result = compute_lifecycle(df, platforms, region)

    shared.cache.set("lifecycle", params, result)

    return result

REGIONS = ["na", "eu", "jp", "other"]

def compute_regions(df, group_by="genre"):
    """Return shares within each region; zero-total regions have zero shares."""
    if group_by not in ("genre", "platform"):
        raise ValueError("group_by must be genre or platform")
    result = {"group_by": group_by, "regions": list(REGIONS), "rows": []}
    if df.empty:
        return result

    columns = [f"{region}_sales" for region in REGIONS]
    grouped = df.groupby(group_by)[columns].sum()
    totals = grouped.sum()
    shares = grouped.div(totals.where(totals != 0)).fillna(0)
    shares.columns = REGIONS
    shares.index.name = "group"
    result["rows"] = shares.reset_index().to_dict(orient="records")
    return result

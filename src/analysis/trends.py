REGION_COLUMNS = {
    "na": "na_sales",
    "eu": "eu_sales",
    "jp": "jp_sales",
    "other": "other_sales",
    "global": "global_sales",
}


def compute_trends(df, region="global", window=3):
    """Return yearly sales for the region and their rolling average over window years."""
    if df.empty:
        return {"region": region, "window": window, "points": []}

    yearly = df.groupby("year")[REGION_COLUMNS[region]].sum()
    all_years = range(yearly.index.min(), yearly.index.max() + 1)
    yearly = yearly.reindex(all_years, fill_value=0)
    rolling = yearly.rolling(window, min_periods=1).mean()

    points = []
    for year in yearly.index:
        points.append({
            "year": int(year),
            "sales": round(float(yearly[year]), 2),
            "rolling_avg": round(float(rolling[year]), 2),
        })
    return {"region": region, "window": window, "points": points}


import pandas as pd


def compute_lifecycle(df, platforms, region="global"):
    results = []
    sales_column = f"{region}_sales"

    for platform in sorted(set(platforms)):
        platform_df = df[df["platform"] == platform].copy()

        if platform_df.empty:
            continue

        yearly_sales = (
            platform_df.groupby("year")[sales_column]
            .sum()
            .sort_index()
        )

        launch_year = int(yearly_sales.index.min())
        peak_year = int(yearly_sales.idxmax())
        last_year = int(yearly_sales.index.max())

        points = []

        for year, sales in yearly_sales.items():
            points.append({
                "years_since_launch": int(year) - launch_year,
                "sales": float(sales)
            })

        results.append({
            "platform": platform,
            "launch_year": launch_year,
            "peak_year_offset": peak_year - launch_year,
            "years_active": last_year - launch_year + 1,
            "points": points
        })

    return {"platforms": results}

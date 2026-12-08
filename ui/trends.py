import pandas as pd
import requests
import streamlit as st

REGIONS = ["global", "na", "eu", "jp", "other"]


def render(api_url):
    """Draw the Sales Trends tab."""
    st.subheader("How have sales of a genre or platform risen and fallen over time?")
    try:
        meta = requests.get(f"{api_url}/meta").json()
    except requests.ConnectionError:
        st.error(f"Cannot reach the API at {api_url}. Is uvicorn running?")
        return
    if not meta["genres"]:
        st.info("Upload vgsales.csv in the sidebar to get started.")
        return

    left, middle, right = st.columns(3)
    genre = left.selectbox("Genre", ["All"] + meta["genres"], key="trends_genre")
    platform = middle.selectbox("Platform", ["All"] + meta["platforms"], key="trends_platform")
    region = right.selectbox("Region", REGIONS, key="trends_region")
    start_year, end_year = st.slider(
        "Years",
        meta["min_year"],
        meta["max_year"],
        (meta["min_year"], min(2016, meta["max_year"])),
        key="trends_years",
    )
    window = st.slider("Rolling average window (years)", 1, 10, 3, key="trends_window")

    params = {
        "genre": None if genre == "All" else genre,
        "platform": None if platform == "All" else platform,
        "region": region,
        "start_year": start_year,
        "end_year": end_year,
        "window": window,
    }
    response = requests.get(f"{api_url}/analysis/trends", params=params)
    if not response.ok:
        st.error(response.json().get("detail", "Request failed."))
        return

    points = response.json()["points"]
    if not points:
        st.info("No games match these filters.")
        return
    chart = pd.DataFrame(points).set_index("year")[["sales", "rolling_avg"]]
    chart.index = chart.index.astype(str)
    st.line_chart(chart, x_label="Year", y_label="Sales (millions of units)")

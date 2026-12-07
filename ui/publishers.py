"""Streamlit tab for publisher rankings."""

import altair as alt
import pandas as pd
import requests
import streamlit as st


def fetch_data(api_url, endpoint, params=None):
    """Request API data and display any errors."""
    try:
        response = requests.get(
            f"{api_url}{endpoint}",
            params=params,
            timeout=15,
        )
    except requests.RequestException:
        st.error("Cannot reach the API. Make sure it is running.")
        return None

    if not response.ok:
        try:
            message = response.json().get("detail", "Request failed.")
        except ValueError:
            message = "Request failed."
        st.error(message)
        return None

    return response.json()


def sales_chart(rows, category):
    """Draw a horizontal sales chart."""
    chart = (
        alt.Chart(pd.DataFrame(rows))
        .mark_bar()
        .encode(
            x=alt.X("sales:Q", title="Global sales (millions of copies)"),
            y=alt.Y(f"{category}:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip(f"{category}:N"),
                alt.Tooltip("sales:Q", format=".2f"),
            ],
        )
    )
    st.altair_chart(chart, use_container_width=True)


def render(api_url):
    st.header("Publisher Leaderboard")
    st.write("Which publishers sold the most games?")

    meta = fetch_data(api_url, "/meta")
    if meta is None:
        return

    if meta["min_year"] is None:
        st.info("Upload a game sales CSV to get started.")
        return

    min_year = int(meta["min_year"])
    max_year = int(meta["max_year"])
    default_end = max(min_year, min(2016, max_year))

    genre = st.selectbox(
        "Genre",
        ["All genres"] + meta["genres"],
        key="publishers_genre",
    )

    left, right = st.columns(2)
    with left:
        start_year = st.number_input(
            "Start year",
            min_value=min_year,
            max_value=max_year,
            value=min_year,
            key="publishers_start",
        )
    with right:
        end_year = st.number_input(
            "End year",
            min_value=min_year,
            max_value=max_year,
            value=default_end,
            key="publishers_end",
        )

    top_n = st.slider(
        "Number of publishers",
        min_value=1,
        max_value=25,
        value=10,
        key="publishers_top_n",
    )

    if start_year > end_year:
        st.error("Start year cannot be greater than end year.")
        return

    params = {
        "top_n": top_n,
        "start_year": start_year,
        "end_year": end_year,
    }
    if genre != "All genres":
        params["genre"] = genre

    result = fetch_data(api_url, "/analysis/publishers", params)
    if result is None:
        return

    if not result["top_publishers"]:
        st.info("No games match these filters.")
        return

    st.metric(
        "Top 5 publishers' combined market share",
        f"{result['top5_share']:.1%}",
    )
    st.caption("Share of sales within the selected genre and year range.")
    sales_chart(result["top_publishers"], "publisher")

    st.subheader("Explore a publisher")
    publisher = st.selectbox(
        "Publisher",
        meta["publishers"],
        key="publishers_selected",
    )

    breakdown = fetch_data(
        api_url,
        "/analysis/publishers",
        {**params, "publisher": publisher},
    )
    if breakdown is None:
        return

    if breakdown["genres"]:
        sales_chart(breakdown["genres"], "genre")
    else:
        st.info("This publisher has no games matching these filters.")
import altair as alt
import pandas as pd
import requests
import streamlit as st

REGION_NAMES = {"na": "North America", "eu": "Europe", "jp": "Japan", "other": "Other"}


def render(api_url):
    """Draw the Regional Mix tab."""
    st.subheader("Regional Mix")
    st.write("Compare the share of each region's recorded sales by genre or platform.")
    try:
        response = requests.get(f"{api_url}/meta", timeout=10)
        response.raise_for_status()
        meta = response.json()
    except (requests.RequestException, ValueError):
        st.error("Could not load dataset information. Check that the API is running.")
        return
    if meta["min_year"] is None:
        st.info("Upload vgsales.csv in the sidebar to explore regional sales.")
        return

    group_by = st.radio("Compare by", ["genre", "platform"], format_func=str.title,
                        horizontal=True, key="regions_group_by")
    first, last = meta["min_year"], meta["max_year"]
    if first == last:
        start, end = first, last
        st.caption(f"Release year: {first}")
    else:
        default_end = max(first, min(last, 2016))
        start, end = st.slider("Release years", first, last, (first, default_end),
                               key="regions_years")
    try:
        response = requests.get(f"{api_url}/analysis/regions", params={
            "group_by": group_by, "start_year": start, "end_year": end,
        }, timeout=10)
        if not response.ok:
            st.error(response.json().get("detail", "Could not calculate regional shares."))
            return
        result = response.json()
    except (requests.RequestException, ValueError):
        st.error("Could not load regional shares. Check the API connection and try again.")
        return
    if not result["rows"]:
        st.info("No games match this release-year range.")
        return

    table = pd.DataFrame(result["rows"])
    active_regions = [region for region in result["regions"] if table[region].sum() > 0]
    if not active_regions:
        st.info("No recorded regional sales in this release-year range.")
        return
    long = table.melt(id_vars="group", value_vars=active_regions,
                      var_name="region", value_name="share")
    long["region"] = long["region"].map(REGION_NAMES)
    chart = alt.Chart(long).mark_rect().encode(
        x=alt.X("region:N", title="Region", sort=list(REGION_NAMES.values()),
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("group:N", title=group_by.title(), sort="ascending",
                axis=alt.Axis(labelOverlap=False, labelLimit=180, labelPadding=8)),
        color=alt.Color("share:Q", title="Market share", scale=alt.Scale(domain=[0, 1]),
                        legend=alt.Legend(format=".0%")),
        tooltip=[alt.Tooltip("group:N", title=group_by.title()),
                 alt.Tooltip("region:N", title="Region"),
                 alt.Tooltip("share:Q", title="Share", format=".1%")],
    ).properties(height=max(180, len(table) * 32))
    st.altair_chart(chart, width="stretch")

    if len(active_regions) >= 2:
        gaps = table[active_regions].max(axis=1) - table[active_regions].min(axis=1)
        row = table.loc[gaps.idxmax()]
        if gaps.max() > 0:
            high = row[active_regions].astype(float).idxmax()
            low = row[active_regions].astype(float).idxmin()
            st.caption(f"Largest regional difference: {row['group']} accounts for "
                       f"{row[high]:.1%} in {REGION_NAMES[high]} versus "
                       f"{row[low]:.1%} in {REGION_NAMES[low]} "
                       f"({gaps.max() * 100:.1f} percentage points).")
        else:
            st.caption("The regional sales mixes are identical for this selection.")
    missing = [REGION_NAMES[r] for r in result["regions"] if r not in active_regions]
    if missing:
        st.caption(f"No recorded sales for: {', '.join(missing)}; excluded from comparison.")

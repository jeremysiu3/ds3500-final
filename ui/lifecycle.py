
import pandas as pd
import requests
import streamlit as st


def render(api_url):
    st.header("Console Lifecycles")

    st.write(
        "Compare console sales and popularity "
        "based on years since launch."
    )

    try:
        response = requests.get(
            f"{api_url}/meta", timeout=10
        )
        response.raise_for_status()
        available = response.json()["platforms"]

        if not available:
            st.info("Upload a dataset first.")
            return

        platforms = st.multiselect(
            "Select consoles",
            available,
            default=available[:3],
            max_selections=6,
            key="lifecycle_platforms"
        )

        region = st.selectbox(
            "Select region",
            ["global", "na", "eu", "jp", "other"],
            key="lifecycle_region"
        )

        if not platforms:
            st.info("Select at least one console.")
            return

        response = requests.get(
            f"{api_url}/analysis/lifecycle",
            params={
                "platforms": platforms,
                "region": region
            },
            timeout=10
        )

        if not response.ok:
            st.error(response.json().get("detail"))
            return

        results = response.json()["platforms"]

        chart_rows = []
        summary_rows = []

        for result in results:
            platform = result["platform"]

            summary_rows.append({
                "Console": platform,
                "Launch Year": result["launch_year"],
                "Years to Peak": result["peak_year_offset"],
                "Years Active": result["years_active"]
            })

            for point in result["points"]:
                chart_rows.append({
                    "Console": platform,
                    "Years Since Launch": point["years_since_launch"],
                    "Sales": point["sales"]
                })

        if not chart_rows:
            st.info("No sales data found.")
            return

        chart_df = pd.DataFrame(chart_rows)

        st.subheader("Console Sales Over Time")

        st.line_chart(
            chart_df,
            x="Years Since Launch",
            y="Sales",
            color="Console"
        )

        st.caption("Sales are measured in millions of units.")

        st.subheader("Console Lifecycle Summary")

        st.dataframe(
            pd.DataFrame(summary_rows),
            hide_index=True
        )

        st.caption(
            "Launch year represents the first recorded "
            "year in the dataset."
        )

    except requests.RequestException as error:
        st.error(f"API request failed: {error}")

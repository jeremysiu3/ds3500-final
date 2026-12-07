import requests
import streamlit as st

from ui import lifecycle, publishers, regions, trends

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Video Game Sales Explorer", layout="wide")
st.title("Video Game Sales Explorer")

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload vgsales.csv", type="csv")
    if uploaded is not None and st.button("Upload"):
        try:
            response = requests.post(
                f"{API_URL}/upload",
                files={"file": (uploaded.name, uploaded.getvalue(), "text/csv")},
            )
        except requests.ConnectionError:
            st.error(f"Cannot reach the API at {API_URL}. Is uvicorn running?")
        else:
            if response.ok:
                body = response.json()
                st.success(f"Loaded {body['rows']} games ({body['rows_dropped']} rows dropped for missing years).")
            else:
                st.error(response.json().get("detail", "Upload failed."))

tabs = st.tabs(["Sales Trends", "Regional Mix", "Publishers", "Console Lifecycles"])
for tab, feature in zip(tabs, [trends, regions, publishers, lifecycle]):
    with tab:
        feature.render(API_URL)

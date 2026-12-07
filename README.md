# Video Game Sales Explorer

DS3500 final project. Streamlit UI → FastAPI → fakeredis cache → SQLite.

## Setup
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Data
`data/vgsales.csv` is from [Kaggle](https://www.kaggle.com/datasets/gregorut/videogamesales). Upload it with `POST /upload`.

## Run the API
```bash
python -m uvicorn main:app --reload
```
Open `http://127.0.0.1:8000/docs` to try the endpoints.

## Run the tests
```bash
python -m pytest tests -v
```

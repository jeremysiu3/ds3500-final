# Video Game Sales Explorer

DS3500 final project (Interactive Visualization track). Explore ~40 years of video game sales (16,000+ games) through four tabs:

| Tab | Question |
|---|---|
| Sales Trends | How have sales of a genre or platform risen and fallen over time? |
| Regional Mix | What do players in Japan buy that players in North America don't? |
| Publishers | Who dominates the market, and is it getting more concentrated? |
| Console Lifecycles | How long does a console stay relevant, and which consoles peaked fastest? |

![Sales Trends tab](docs/screenshot.png)

**Architecture:** Streamlit (`app.py`, `ui/`) → FastAPI (`main.py`, `src/routers/`) → cache (fakeredis) → SQLite (`data/games.db`). The UI only talks to the API. Each feature is a pandas function in `src/analysis/`, a router in `src/routers/`, and a tab in `ui/`.

## Setup and run

Requires Python 3.11+.

```bash
git clone https://github.com/jeremysiu3/ds3500-final.git && cd ds3500-final
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

python -m uvicorn main:app --reload   # terminal 1: API at http://127.0.0.1:8000 (docs at /docs)
streamlit run app.py                  # terminal 2: UI at http://localhost:8501
```

## Data

The [Kaggle Video Game Sales dataset](https://www.kaggle.com/datasets/gregorut/videogamesales) is included at `data/vgsales.csv`. The database starts empty: in the Streamlit sidebar, choose `data/vgsales.csv` and click **Upload** (or `curl -F file=@data/vgsales.csv http://127.0.0.1:8000/upload`). The data persists in `data/games.db` across restarts.

On upload, the API checks for the 11 expected columns, validates numeric columns with the MP1 validator, drops rows with no year (271), fills missing publishers with `"Unknown"`, and clears the cache. Expect 16,327 games loaded.

## API

Bad input returns **400** with a `detail` message. `region` is one of `na`, `eu`, `jp`, `other`, `global`.

| Endpoint | Purpose | Parameters |
|---|---|---|
| `GET /health` | Status check | |
| `POST /upload` | Clean and store the CSV; clears the cache | `file` |
| `GET /meta` | Genres, platforms, publishers, year range | |
| `POST /process` | Re-run the MP1 pipeline on stored data; clears the cache | JSON config |
| `GET /analysis/trends` | Yearly sales and rolling average | `genre`, `platform`, `region`, `start_year`, `end_year`, `window` (1-10) |
| `GET /analysis/regions` | Each group's share of each region's sales | `group_by` (`genre`/`platform`), `start_year`, `end_year` |
| `GET /analysis/publishers` | Top publishers and top-5 share, or one publisher's genres | `top_n` (1-25), `genre`, `publisher`, `start_year`, `end_year` |
| `GET /analysis/lifecycle` | Sales by years since launch | `platforms` (1-6), `region` |

## Caching

Every `/analysis/*` response is cached in fakeredis by `AnalysisCache` (`src/cache.py`).

- **Key:** feature name plus sorted, non-null parameters, e.g. `trends:end_year=2016:genre=Action:region=na:start_year=2000:window=3`. List values are sorted, so parameter order never creates a new entry.
- **Reuse:** a repeated request skips SQLite and returns the cached JSON.
- **Invalidation:** `/upload` and `/process` clear the whole cache. Entries also expire after 300 s.
- **Logging:** the API terminal prints `Cache HIT` / `Cache MISS` with the key.

## Tests

```bash
python -m pytest tests -v
```

Tests use `fixtures/sample_games.csv` (16 rows with hand-checkable totals; 14 survive cleaning) and a fresh temporary database and cache per test, so `data/games.db` is never touched.

## Features and contributions

Each feature was built on its own branch and merged by pull request. Jeremy also built the shared foundation (schema, `GameStorage`, `/upload`, `/meta`, `AnalysisCache`, Streamlit shell), tested in `tests/test_foundation.py`: upload cleaning, bad-file rejection, filtering, cache-key ordering, invalidation, and `/meta`.

| Member | Feature | What it does | Tests | PR |
|---|---|---|---|---|
| Jeremy | Sales Trends | Line chart of yearly sales plus a rolling average, filtered by genre, platform, region, and years | `test_trends.py`: rolling average with a zero-filled gap year, regional columns, empty data, six 400 cases, cache hit | [#1](https://github.com/jeremysiu3/ds3500-final/pull/1) |
| Kevin | Regional Mix | Heatmap of each genre's or platform's share of each region, with a caption naming the largest difference | `test_regions.py`: shares sum to 1, 400s, caching and invalidation; `test_regions_ui.py`: controls call the API, empty DB, API down | [#4](https://github.com/jeremysiu3/ds3500-final/pull/4) |
| Shan | Publisher Leaderboard | Bar chart of the top N publishers with top-5 market share, plus one publisher's sales by genre | `test_publishers.py`: sorting and `top_n`, genre breakdown and filter, 400s, top-5 share independent of `top_n` | [#2](https://github.com/jeremysiu3/ds3500-final/pull/2) |
| Anirv | Console Lifecycles | Up to six consoles overlaid on a years-since-launch axis, with launch, peak, and years-active table | `test_lifecycle.py`: all start at year 0, peak and years active, 400s, platform order shares a cache entry | [#3](https://github.com/jeremysiu3/ds3500-final/pull/3) |

## Limitations

- Sales are millions of units, not revenue, and only games selling over 100,000 copies are included. VGChartz figures are partly estimates.
- Multi-platform games appear once per platform.
- Data was scraped around 2016, so later years are nearly empty; `end_year` defaults to 2016.
- The cache is in-memory and empties when the API restarts.

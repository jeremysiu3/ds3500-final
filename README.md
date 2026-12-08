# Video Game Sales Explorer

DS3500 final project, Interactive Visualization track.

Video Game Sales Explorer lets you explore about 40 years of video game sales (16,000+ games) through filters and charts. Each tab answers one question:

| Tab | Question |
|---|---|
| Sales Trends | How have sales of a genre or platform risen and fallen over time? |
| Regional Mix | What do players in Japan buy that players in North America don't? |
| Publishers | Who dominates the market, and is it getting more concentrated? |
| Console Lifecycles | How long does a console stay relevant, and which consoles peaked fastest? |

![Sales Trends tab](docs/screenshot.png)

## Architecture

```
Streamlit (app.py, ui/)  --HTTP-->  FastAPI (main.py, src/routers/)  -->  cache (fakeredis)  -->  SQLite (data/games.db)
                                            |
                                            +--> data_pipeline/ (MP1 validation and cleaning) on /upload and /process
```

- Streamlit never touches the database. Every chart is drawn from a FastAPI response, requested with `requests`.
- Each analysis endpoint checks the cache first. On a miss it loads the filtered games from SQLite with `GameStorage.get_filtered` (parameterized SQL), computes the result with pandas, caches it, and returns JSON.
- Each feature has three parts: a pure pandas function in `src/analysis/`, an API router in `src/routers/`, and a Streamlit tab in `ui/`.

```
main.py              FastAPI app: /health, /upload, /meta, /process, includes the feature routers
app.py               Streamlit entry point: sidebar upload and the four tabs
data_pipeline/       MP1 validation and cleaning functions
src/database.py      SQLite connection and games table schema
src/storage.py       GameStorage: save, get_filtered, get_meta
src/cache.py         AnalysisCache: cache keys, get/set, invalidation, TTL
src/shared.py        The shared storage and cache objects used by main.py and the routers
src/middleware.py    Request logging with request IDs (MP2)
src/models.py        Pydantic request and response models
src/analysis/        One pandas analysis module per feature
src/routers/         One FastAPI router per feature
ui/                  One Streamlit render(api_url) function per tab
tests/               pytest tests (one file per feature, plus the foundation)
fixtures/            sample_games.csv: a small CSV with hand-checkable totals for tests
```

## Setup

Requires Python 3.11 or newer.

```bash
git clone https://github.com/jeremysiu3/ds3500-final.git
cd ds3500-final
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Data

The dataset is included at `data/vgsales.csv`. It is the [Video Game Sales dataset on Kaggle](https://www.kaggle.com/datasets/gregorut/videogamesales) (16,598 rows, scraped from VGChartz around 2016). To re-download it, save `vgsales.csv` from that page into `data/`.

The app starts with an empty database, so load the data once after starting the app (see below). The data is saved in `data/games.db` and stays loaded across restarts. Uploading runs these cleaning steps:

- Lowercases the column names (`NA_Sales` becomes `na_sales`) and checks that all 11 expected columns are present.
- Uses the MP1 validator so year, rank, and the sales columns are numeric.
- Drops rows with no year (271 rows) and reports the count.
- Fills a missing publisher with `"Unknown"`.
- Replaces the stored data and clears the cache.

## Run

Use two terminals, both with the virtual environment activated.

```bash
# Terminal 1: API on http://127.0.0.1:8000 (interactive docs at /docs)
python -m uvicorn main:app --reload

# Terminal 2: UI on http://localhost:8501
streamlit run app.py
```

In the Streamlit sidebar, choose `data/vgsales.csv` and click **Upload**. It should report 16,327 games loaded and 271 rows dropped. You can also upload it directly with:

```bash
curl -F file=@data/vgsales.csv http://127.0.0.1:8000/upload
```

## API endpoints

Bad input (unknown genre, platform, or publisher, values out of range, `start_year > end_year`) returns **400** with a `detail` message. `end_year` defaults to 2016 (see Limitations).

| Method | Endpoint | Purpose | Main parameters |
|---|---|---|---|
| GET | `/health` | Status check | |
| POST | `/upload` | Upload, clean, and store `vgsales.csv`; clears the cache | `file` |
| GET | `/meta` | Distinct genres, platforms, publishers, and the year range, used to fill the UI dropdowns | |
| POST | `/process` | Run the MP1 validation and cleaning pipeline on the stored data; clears the cache | JSON config |
| GET | `/analysis/trends` | Yearly sales and a rolling average | `genre`, `platform`, `region`, `start_year`, `end_year`, `window` (1-10) |
| GET | `/analysis/regions` | Each genre's or platform's share of each region's sales | `group_by` (`genre`\|`platform`), `start_year`, `end_year` |
| GET | `/analysis/publishers` | Top publishers and top-5 market share, or one publisher's genre breakdown | `top_n` (1-25), `genre`, `publisher`, `start_year`, `end_year` |
| GET | `/analysis/lifecycle` | Sales by years since launch for up to 6 consoles | `platforms` (repeatable, 1-6), `region` |

`region` is one of `na`, `eu`, `jp`, `other`, `global`.

## Tests

```bash
python -m pytest tests -v
```

The tests use `fixtures/sample_games.csv`, which has 16 rows with known totals. Two rows have the year "N/A" and one has no publisher, so 14 rows survive cleaning. `tests/conftest.py` gives every test a fresh temporary SQLite database and an empty cache, so the tests never touch `data/games.db`.

## Caching

- **What is cached:** the full JSON response of every `/analysis/*` endpoint, stored in fakeredis (an in-memory Redis) by `AnalysisCache` in `src/cache.py`.
- **Key:** the feature name plus every request parameter that affects the result, sorted by name so the parameter order doesn't matter. `None` parameters are skipped, and list parameters such as `platforms` are sorted too. For example:
  ```
  trends:end_year=2016:genre=Action:region=na:start_year=2000:window=3
  ```
- **Reuse:** a repeated request with the same parameters returns the cached response without querying SQLite. `tests/test_trends.py::test_trends_second_call_hits_cache` checks this.
- **Invalidation:** `POST /upload` and `POST /process` replace the stored data, so both clear the whole cache.
- **TTL:** every entry expires after 300 seconds as a backstop.
- **Logging:** the API terminal logs `Cache HIT: <key>` and `Cache MISS: <key>` for every analysis request.

## Features and contributions

Each member built one feature beyond MPs 1-3, on its own branch, merged through a pull request. Jeremy also ported and adapted the shared foundation from MPs 1-3: the games schema, `GameStorage`, `/upload`, `/meta`, `AnalysisCache`, and the Streamlit shell.

| Member | Feature | Branch | Endpoint | Test file | PR |
|---|---|---|---|---|---|
| Jeremy | Sales Trends (+ foundation) | `feature/sales-trends` | `GET /analysis/trends` | `tests/test_trends.py` (foundation: `tests/test_foundation.py`) | [#1](https://github.com/jeremysiu3/ds3500-final/pull/1) |
| Kevin | Regional Mix | `feature/regional-mix` | `GET /analysis/regions` | `tests/test_regions.py`, `tests/test_regions_ui.py` | [#4](https://github.com/jeremysiu3/ds3500-final/pull/4) |
| Shan | Publisher Leaderboard | `feature/publishers` | `GET /analysis/publishers` | `tests/test_publishers.py` | [#2](https://github.com/jeremysiu3/ds3500-final/pull/2) |
| Anirv | Console Lifecycles | `feature/platform-lifecycle` | `GET /analysis/lifecycle` | `tests/test_lifecycle.py` | [#3](https://github.com/jeremysiu3/ds3500-final/pull/3) |

### Sales Trends (Jeremy)

Pick a genre, platform, region, year range, and rolling-average window. The tab draws a line chart of yearly sales and the rolling average. `compute_trends` in `src/analysis/trends.py` sums the region's sales by year, fills years with no games with 0, and takes `rolling(window, min_periods=1).mean()`.

Tests (`tests/test_trends.py`):
- `test_compute_trends_rolling_average`: the fixture's Action sales (9, 5, 0, 4, 2) produce rolling averages of 9, 7, 4.67, 3, 2. This includes a filled 0 for 2002.
- `test_compute_trends_region_and_empty`: the regional columns are used, and empty data returns no points.
- `test_trends_bad_input_returns_400`: `window=0`, `window=11`, an unknown region, `start_year > end_year`, an unknown genre, and an unknown platform each return 400.
- `test_trends_second_call_hits_cache`: the second identical request is served from the cache without querying the database.

Foundation tests (`tests/test_foundation.py`) cover upload cleaning and N/A-year removal, rejection of bad uploads, `get_filtered`, cache-key ordering, cache invalidation on upload, and `/meta`.

### Regional Mix (Kevin)

Choose to group by genre or platform and pick a year range. A heatmap shows each group's share of North American, European, Japanese, and other sales, and a caption names the largest regional difference. Tests: `tests/test_regions.py` checks that the shares for each region sum to 1, that bad `group_by` and year values return 400, and the caching and cache invalidation on upload. `tests/test_regions_ui.py` checks that the tab's controls call the API and that it handles an empty database or an unreachable API.

### Publisher Leaderboard (Shan)

Shows a horizontal bar chart of the top N publishers by global sales, with the combined market share of the top 5. Results can be filtered by genre and year range, and a single publisher can be selected to see its sales by genre. Tests (`tests/test_publishers.py`) check that rankings are sorted and limited to `top_n`, the per-publisher genre breakdown, genre filtering, 400 responses for invalid inputs, and that the top-5 share does not depend on `top_n`.

### Console Lifecycles (Anirv)

Select up to six consoles to overlay their sales on a shared "years since launch" axis. A table lists each console's launch year, peak year, and years active. Tests (`tests/test_lifecycle.py`) check that every console starts at year 0, the peak and years-active statistics, that unknown platforms, invalid regions, and an empty platform list return 400, and that the same platforms in a different order share one cache entry.

## Limitations

- Sales are millions of **units sold**, not revenue.
- The dataset only includes games that sold more than 100,000 copies, so small games are missing.
- A game released on several platforms appears once per platform.
- The data was scraped around 2016, so 2017 onward is nearly empty. `end_year` defaults to 2016 so the trend lines don't appear to crash.
- 271 rows with no release year are dropped during upload.
- VGChartz figures are partly estimates.
- The cache lives in the API process's memory, so restarting the API empties it.

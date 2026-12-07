from src import AnalysisCache, shared


def test_upload_cleans_data(uploaded_games, test_storage):
    assert uploaded_games == {"filename": "sample_games.csv", "rows": 14, "rows_dropped": 2}
    df = test_storage.get()
    assert len(df) == 14
    assert df["year"].notna().all()
    assert (df["publisher"] == "Unknown").sum() == 1
    assert df["global_sales"].sum() == 76.0


def test_upload_rejects_bad_files(client):
    response = client.post("/upload", files={"file": ("games.txt", b"a,b\n1,2\n", "text/plain")})
    assert response.status_code == 400
    response = client.post("/upload", files={"file": ("games.csv", b"a,b\n1,2\n", "text/csv")})
    assert response.status_code == 400


def test_get_filtered(uploaded_games, test_storage):
    df = test_storage.get_filtered(genre="Action", start_year=2001)
    assert list(df["name"]) == ["Game C", "Game F", "Game M"]
    df = test_storage.get_filtered(platform="Wii", publisher="Nintendo", end_year=2003)
    assert list(df["name"]) == ["Game G", "Game H"]


def test_cache_key_ignores_param_order():
    cache = AnalysisCache()
    a = cache.make_key("trends", {"genre": "Action", "window": 3, "platform": None})
    b = cache.make_key("trends", {"window": 3, "genre": "Action"})
    assert a == b == "trends:genre=Action:window=3"
    assert cache.make_key("lifecycle", {"platforms": ["Wii", "PS2"]}) == \
        cache.make_key("lifecycle", {"platforms": ["PS2", "Wii"]})


def test_upload_invalidates_cache(client, uploaded_games, sample_csv_bytes):
    shared.cache.set("trends", {"window": 3}, {"points": []})
    assert shared.cache.get("trends", {"window": 3}) is not None
    client.post("/upload", files={"file": ("sample_games.csv", sample_csv_bytes, "text/csv")})
    assert shared.cache.get("trends", {"window": 3}) is None


def test_meta(client, uploaded_games):
    response = client.get("/meta")
    assert response.status_code == 200
    assert response.json() == {
        "genres": ["Action", "Platform", "Role-Playing", "Sports"],
        "platforms": ["DS", "PS2", "Wii", "X360"],
        "publishers": ["Activision", "Electronic Arts", "Nintendo", "Sony", "Unknown"],
        "min_year": 2000,
        "max_year": 2004,
    }


def test_meta_empty(client):
    assert client.get("/meta").json()["genres"] == []

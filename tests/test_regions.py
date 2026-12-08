import pytest

from src import shared
from src.analysis.regions import compute_regions


@pytest.mark.parametrize("group_by", ["genre", "platform"])
def test_region_shares(uploaded_games, test_storage, group_by):
    result = compute_regions(test_storage.get(), group_by)
    assert result["group_by"] == group_by
    assert result["regions"] == ["na", "eu", "jp", "other"]
    for region in result["regions"]:
        assert sum(row[region] for row in result["rows"]) == pytest.approx(1)
    if group_by == "genre":
        rpg = next(row for row in result["rows"] if row["group"] == "Role-Playing")
        assert rpg == {"group": "Role-Playing", "na": pytest.approx(2 / 29),
                       "eu": pytest.approx(2 / 21), "jp": 0.6, "other": 0.0}


def test_zero_sales_and_empty_data(uploaded_games, test_storage):
    df = test_storage.get()
    df["jp_sales"] = 0
    assert all(row["jp"] == 0 for row in compute_regions(df)["rows"])
    assert compute_regions(df.iloc[:0])["rows"] == []


def test_invalid_analysis_group():
    with pytest.raises(ValueError, match="group_by"):
        compute_regions(None, "banana")


def test_endpoint_filters_and_cache(client, uploaded_games, monkeypatch):
    params = {"group_by": "genre", "start_year": 2001, "end_year": 2001}
    first = client.get("/analysis/regions", params=params)
    assert first.status_code == 200
    rows = {row["group"]: row for row in first.json()["rows"]}
    assert set(rows) == {"Action", "Role-Playing"}
    assert rows["Role-Playing"]["jp"] == pytest.approx(9 / 10)

    def unexpected_read(**kwargs):
        pytest.fail("Repeated request should use the cached response")

    with monkeypatch.context() as patch:
        patch.setattr(shared.storage, "get_filtered", unexpected_read)
        assert client.get("/analysis/regions", params=params).json() == first.json()

    for changed in [dict(params, group_by="platform"), dict(params, start_year=2000),
                    dict(params, end_year=2002)]:
        response = client.get("/analysis/regions", params=changed)
        assert response.status_code == 200
        assert response.json() != first.json()


@pytest.mark.parametrize("params", [
    {"group_by": "banana"}, {"start_year": 2005, "end_year": 2000},
    {"start_year": "abc"}, {"end_year": "2000.5"},
    {"start_year": 0}, {"end_year": 10000},
])
def test_bad_inputs_return_400(client, params):
    assert client.get("/analysis/regions", params=params).status_code == 400


def test_empty_database_and_empty_range(client, uploaded_games):
    assert client.get("/analysis/regions", params={"start_year": 2010}).json()["rows"] == []
    shared.storage.save(shared.storage.get().iloc[:0])
    shared.cache.invalidate()
    assert client.get("/analysis/regions").json() == {
        "group_by": "genre", "regions": ["na", "eu", "jp", "other"], "rows": []}


def test_upload_invalidates_regions(client, uploaded_games, sample_csv_bytes):
    client.get("/analysis/regions")
    assert shared.cache.get("regions", {"group_by": "genre", "start_year": None,
                                        "end_year": 2016}) is not None
    client.post("/upload", files={"file": ("sample.csv", sample_csv_bytes, "text/csv")})
    assert shared.cache.get("regions", {"group_by": "genre", "start_year": None,
                                        "end_year": 2016}) is None

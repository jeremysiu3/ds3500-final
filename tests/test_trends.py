import pytest

from src import shared
from src.analysis.trends import compute_trends


def test_compute_trends_rolling_average(uploaded_games, test_storage):
    df = test_storage.get_filtered(genre="Action")
    result = compute_trends(df, "global", 3)
    assert result["points"] == [
        {"year": 2000, "sales": 9.0, "rolling_avg": 9.0},
        {"year": 2001, "sales": 5.0, "rolling_avg": 7.0},
        {"year": 2002, "sales": 0.0, "rolling_avg": 4.67},
        {"year": 2003, "sales": 4.0, "rolling_avg": 3.0},
        {"year": 2004, "sales": 2.0, "rolling_avg": 2.0},
    ]


def test_compute_trends_region_and_empty(uploaded_games, test_storage):
    df = test_storage.get_filtered(genre="Action")
    sales = [point["sales"] for point in compute_trends(df, "na", 1)["points"]]
    assert sales == [4.0, 2.0, 0.0, 2.0, 1.0]
    assert compute_trends(df.iloc[0:0])["points"] == []


@pytest.mark.parametrize("params", [
    {"window": 0},
    {"window": 11},
    {"region": "mars"},
    {"start_year": 2004, "end_year": 2000},
    {"genre": "Cooking"},
    {"platform": "N64"},
])
def test_trends_bad_input_returns_400(client, uploaded_games, params):
    response = client.get("/analysis/trends", params=params)
    assert response.status_code == 400


def test_trends_second_call_hits_cache(client, uploaded_games, monkeypatch):
    params = {"genre": "Action", "start_year": 2000, "end_year": 2004}
    first = client.get("/analysis/trends", params=params)
    assert first.status_code == 200
    assert len(first.json()["points"]) == 5

    def fail_if_called(*args, **kwargs):
        pytest.fail("A cache hit should not query the database")

    monkeypatch.setattr(shared.storage, "get_filtered", fail_if_called)
    monkeypatch.setattr(shared.storage, "get_meta", fail_if_called)
    second = client.get("/analysis/trends", params=params)
    assert second.status_code == 200
    assert second.json() == first.json()

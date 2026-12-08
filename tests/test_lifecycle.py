
from src import shared
from src.analysis.lifecycle import compute_lifecycle


def test_lifecycle_starts_at_zero(
    uploaded_games, test_storage
):
    df = test_storage.get()

    result = compute_lifecycle(
        df, ["PS2", "Wii"]
    )

    assert len(result["platforms"]) == 2

    for platform in result["platforms"]:
        assert platform["points"][0]["years_since_launch"] == 0


def test_lifecycle_statistics(
    uploaded_games, test_storage
):
    df = test_storage.get()

    result = compute_lifecycle(df, ["PS2"])
    ps2 = result["platforms"][0]

    assert ps2["launch_year"] == 2000
    assert ps2["peak_year_offset"] == 0
    assert ps2["years_active"] == 5
    assert ps2["points"][0]["sales"] == 15.0


def test_unknown_platform(client, uploaded_games):
    response = client.get(
        "/analysis/lifecycle",
        params={"platforms": "UnknownConsole"}
    )

    assert response.status_code == 400


def test_lifecycle_cache_order(
    client, uploaded_games, caplog
):
    caplog.set_level("INFO")

    first = client.get(
        "/analysis/lifecycle",
        params={"platforms": ["PS2", "Wii"]}
    )

    second = client.get(
        "/analysis/lifecycle",
        params={"platforms": ["Wii", "PS2"]}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert "Cache HIT: lifecycle:" in caplog.text


def test_invalid_region(client, uploaded_games):
    response = client.get(
        "/analysis/lifecycle",
        params={
            "platforms": "PS2",
            "region": "invalid"
        }
    )

    assert response.status_code == 400


def test_missing_platforms(client, uploaded_games):
    response = client.get("/analysis/lifecycle")

    assert response.status_code == 400

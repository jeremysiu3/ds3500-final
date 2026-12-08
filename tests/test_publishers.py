"""Tests for publisher rankings and genre breakdowns."""

import pandas as pd
import pytest

from src.analysis.publishers import analyze_publishers


def test_publisher_rankings(client, uploaded_games):
    response = client.get("/analysis/publishers", params={"top_n": 3})

    assert response.status_code == 200
    result = response.json()
    publishers = result["top_publishers"]

    assert len(publishers) == 3
    assert [row["publisher"] for row in publishers] == [
        "Nintendo",
        "Activision",
        "Electronic Arts",
    ]
    assert [row["sales"] for row in publishers] == [35, 20, 10]
    assert publishers[0]["share"] == pytest.approx(35 / 76)
    assert result["top5_share"] == pytest.approx(1)


def test_publisher_breakdown(client, uploaded_games):
    response = client.get(
        "/analysis/publishers",
        params={"publisher": "Nintendo"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "publisher": "Nintendo",
        "genres": [
            {"genre": "Platform", "sales": 20},
            {"genre": "Sports", "sales": 8},
            {"genre": "Role-Playing", "sales": 7},
        ],
    }


def test_publisher_genre_filter(client, uploaded_games):
    response = client.get(
        "/analysis/publishers",
        params={"genre": "Platform"},
    )

    assert response.status_code == 200
    assert response.json()["top_publishers"] == [
        {"publisher": "Nintendo", "sales": 20, "share": 1},
    ]


def test_invalid_publisher_inputs(client, uploaded_games):
    invalid_params = [
        {"top_n": 0},
        {"top_n": 26},
        {"start_year": 2010, "end_year": 2000},
        {"genre": "InvalidGenre"},
        {"publisher": "InvalidPublisher"},
    ]

    for params in invalid_params:
        response = client.get("/analysis/publishers", params=params)
        assert response.status_code == 400


def test_top5_share_is_independent_of_top_n():
    df = pd.DataFrame({
        "publisher": ["A", "B", "C", "D", "E", "F"],
        "global_sales": [30, 25, 20, 15, 7, 3],
    })

    result = analyze_publishers(df, top_n=1)

    assert len(result["top_publishers"]) == 1
    assert result["top_publishers"][0]["share"] == pytest.approx(0.30)
    assert result["top5_share"] == pytest.approx(0.97)
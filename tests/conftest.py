from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main
from src import AnalysisCache, GameStorage, shared


@pytest.fixture
def test_storage(tmp_path):
    return GameStorage(tmp_path / "test_games.db")


@pytest.fixture
def client(test_storage, monkeypatch):
    monkeypatch.setattr(shared, "storage", test_storage)
    monkeypatch.setattr(shared, "cache", AnalysisCache())
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture
def sample_csv_bytes():
    return (Path("fixtures") / "sample_games.csv").read_bytes()


@pytest.fixture
def uploaded_games(client, sample_csv_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample_games.csv", sample_csv_bytes, "text/csv")}
    )
    assert response.status_code == 200
    return response.json()

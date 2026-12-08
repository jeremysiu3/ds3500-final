from unittest.mock import patch

import pytest
import requests
from streamlit.testing.v1 import AppTest


def regional_tab():
    from ui.regions import render
    render("http://testserver")


def api_get(client, url, **kwargs):
    """Adapt the test client's httpx response to the requests interface."""
    actual = client.get(url, params=kwargs.get("params"))
    response = requests.Response()
    response.status_code = actual.status_code
    response._content = actual.content
    return response


def test_tab_controls_call_api(client, uploaded_games):
    calls = []

    def get(url, **kwargs):
        calls.append((url, kwargs.get("params")))
        return api_get(client, url, **kwargs)

    with patch("ui.regions.requests.get", side_effect=get):
        tab = AppTest.from_function(regional_tab).run()
        assert not tab.exception
        assert len(tab.get("vega_lite_chart")) == 1
        assert any("Role-Playing" in caption.value and "60.0%" in caption.value
                   for caption in tab.caption)
        tab.radio[0].set_value("platform").run()
        assert calls[-1][1]["group_by"] == "platform"
        tab.slider[0].set_range(2001, 2001).run()
        assert calls[-1][1] == {"group_by": "platform", "start_year": 2001, "end_year": 2001}
        assert not tab.exception


def test_tab_empty_database(client):
    with patch("ui.regions.requests.get", side_effect=lambda url, **kw: api_get(client, url, **kw)):
        tab = AppTest.from_function(regional_tab).run()
    assert not tab.exception
    assert "Upload" in tab.info[0].value


def test_tab_unreachable_api():
    with patch("ui.regions.requests.get", side_effect=requests.ConnectionError):
        tab = AppTest.from_function(regional_tab).run()
    assert not tab.exception
    assert len(tab.error) == 1


@pytest.mark.parametrize("zero_sales", [False, True])
def test_tab_single_release_year(client, uploaded_games, test_storage, zero_sales):
    df = test_storage.get_filtered(start_year=2001, end_year=2001)
    if zero_sales:
        df[["na_sales", "eu_sales", "jp_sales", "other_sales"]] = 0
    test_storage.save(df)
    with patch("ui.regions.requests.get", side_effect=lambda url, **kw: api_get(client, url, **kw)):
        tab = AppTest.from_function(regional_tab).run()
    assert not tab.exception
    assert len(tab.slider) == 0
    if zero_sales:
        assert "No recorded regional sales" in tab.info[0].value
    else:
        assert any("Other" in caption.value and "No recorded sales" in caption.value
                   for caption in tab.caption)

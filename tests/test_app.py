"""
Tests for the Flask routes in app.py.

Flask has a "test client" - a fake browser that calls our pages without
starting a real server. We replace search.search with a fake function,
so no real Google/SerpApi request is made.
"""

import json

import pytest

import app as app_module
import search

FAKE_RESULTS = [
    {"position": 1, "title": "Inizio", "link": "https://www.inizio.cz/", "snippet": "Marketing"},
    {"position": 2, "title": "Collabim", "link": "https://www.collabim.cz/", "snippet": "SEO"},
]


@pytest.fixture
def client(monkeypatch):
    def fake_search(query, api_key):
        return FAKE_RESULTS

    monkeypatch.setattr(search, "search", fake_search)
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page_has_one_input(client):
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.count("<input") == 1


def test_search_page_shows_results(client):
    response = client.get("/search?q=inizio")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Inizio" in html
    assert "https://www.collabim.cz/" in html


def test_empty_query_redirects_home(client):
    response = client.get("/search?q=")

    assert response.status_code == 302


def test_download_json(client):
    response = client.get("/download?q=inizio&format=json")

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert "attachment" in response.headers["Content-Disposition"]
    data = json.loads(response.get_data(as_text=True))
    assert data == {"query": "inizio", "results": FAKE_RESULTS}


def test_download_csv(client):
    response = client.get("/download?q=inizio&format=csv")
    text = response.get_data(as_text=True)

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert text.splitlines()[0] == "position,title,link,snippet"


def test_download_unknown_format(client):
    response = client.get("/download?q=inizio&format=xml")

    assert response.status_code == 400


def test_search_error_is_shown_on_page(monkeypatch):
    def broken_search(query, api_key):
        raise search.SearchError("Invalid API key.")

    monkeypatch.setattr(search, "search", broken_search)
    client = app_module.app.test_client()

    html = client.get("/search?q=inizio").get_data(as_text=True)

    assert "Invalid API key." in html

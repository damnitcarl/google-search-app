"""
Unit tests for search.py.

We never call the real SerpApi here - we use a fake response (SAMPLE_RESPONSE)
so the tests are fast, free and always give the same result.
"""

import csv
import io
import json

import pytest

import search

# A shortened copy of what SerpApi really returns.
# It contains ads AND organic results, so we can test that ads are ignored.
SAMPLE_RESPONSE = {
    "search_metadata": {"status": "Success"},
    "ads": [
        {"position": 1, "title": "Ad - buy now", "link": "https://ad.example.com"},
    ],
    "organic_results": [
        {
            "position": 1,
            "title": "Inizio - online marketing",
            "link": "https://www.inizio.cz/",
            "snippet": "Online marketing agency.",
            "displayed_link": "www.inizio.cz",
        },
        {
            "position": 2,
            "title": "Collabim",
            "link": "https://www.collabim.cz/",
            "snippet": "SEO tool, keywords, ranking",
        },
    ],
    "related_questions": [{"question": "What is Inizio?"}],
}


# ---------- parse_organic_results ----------

def test_parse_returns_only_organic_results():
    results = search.parse_organic_results(SAMPLE_RESPONSE)

    assert len(results) == 2
    titles = [r["title"] for r in results]
    assert "Ad - buy now" not in titles


def test_parse_returns_correct_fields_and_order():
    results = search.parse_organic_results(SAMPLE_RESPONSE)

    assert results[0] == {
        "position": 1,
        "title": "Inizio - online marketing",
        "link": "https://www.inizio.cz/",
        "snippet": "Online marketing agency.",
    }
    assert results[1]["position"] == 2
    assert results[1]["link"] == "https://www.collabim.cz/"


def test_parse_missing_field_becomes_empty_string():
    raw = {"organic_results": [{"position": 1, "title": "No snippet", "link": "https://a.cz"}]}

    results = search.parse_organic_results(raw)

    assert results[0]["snippet"] == ""


def test_parse_no_organic_results_returns_empty_list():
    assert search.parse_organic_results({"ads": []}) == []


# ---------- results_to_json ----------

def test_results_to_json_is_valid_json_with_same_data():
    results = search.parse_organic_results(SAMPLE_RESPONSE)

    text = search.results_to_json("inizio", results)
    data = json.loads(text)

    assert data["query"] == "inizio"
    assert data["results"] == results


def test_results_to_json_keeps_czech_letters():
    results = [{"position": 1, "title": "Příliš žluťoučký kůň", "link": "", "snippet": ""}]

    text = search.results_to_json("kůň", results)

    assert "Příliš žluťoučký kůň" in text


# ---------- results_to_csv ----------

def test_results_to_csv_has_header_and_rows():
    results = search.parse_organic_results(SAMPLE_RESPONSE)

    text = search.results_to_csv(results)
    rows = list(csv.reader(io.StringIO(text)))

    assert rows[0] == ["position", "title", "link", "snippet"]
    assert rows[1] == ["1", "Inizio - online marketing", "https://www.inizio.cz/", "Online marketing agency."]
    assert len(rows) == 3  # header + 2 results


def test_results_to_csv_handles_commas_in_text():
    # The Collabim snippet contains commas - CSV must quote it so columns don't break
    results = search.parse_organic_results(SAMPLE_RESPONSE)

    text = search.results_to_csv(results)
    rows = list(csv.reader(io.StringIO(text)))

    assert rows[2][3] == "SEO tool, keywords, ranking"


# ---------- fetch_google_results (requests.get is faked) ----------

class FakeResponse:
    """Pretends to be the object that requests.get() returns."""

    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def json(self):
        return self.data


def test_fetch_sends_correct_params(monkeypatch):
    captured = {}

    def fake_get(url, params, timeout):
        captured["url"] = url
        captured["params"] = params
        return FakeResponse(SAMPLE_RESPONSE)

    monkeypatch.setattr(search.requests, "get", fake_get)

    data = search.fetch_google_results("inizio", "my-key")

    assert data == SAMPLE_RESPONSE
    assert captured["url"] == "https://serpapi.com/search.json"
    assert captured["params"]["q"] == "inizio"
    assert captured["params"]["engine"] == "google"
    assert captured["params"]["api_key"] == "my-key"


def test_fetch_raises_error_when_serpapi_returns_error(monkeypatch):
    def fake_get(url, params, timeout):
        return FakeResponse({"error": "Invalid API key."}, status_code=401)

    monkeypatch.setattr(search.requests, "get", fake_get)

    with pytest.raises(search.SearchError, match="Invalid API key"):
        search.fetch_google_results("inizio", "wrong-key")

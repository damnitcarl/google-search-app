"""
search.py - all the "business logic" of the app.

The functions here do not know anything about Flask or HTML.
That makes them easy to unit test: we give them data and check what they return.
"""

import csv
import io
import json

import requests

SERPAPI_URL = "https://serpapi.com/search.json"


class SearchError(Exception):
    """Raised when we could not get results from SerpApi."""


def fetch_google_results(query, api_key):
    """Ask SerpApi to search Google for `query` and return the raw JSON (a dict)."""
    params = {
        "engine": "google",  # we want Google results
        "q": query,          # the keyword phrase from the user
        "api_key": api_key,
        "hl": "cs",          # interface language: Czech
        "gl": "cz",          # country: Czech Republic
    }

    try:
        response = requests.get(SERPAPI_URL, params=params, timeout=30)
    except requests.RequestException as error:
        raise SearchError(f"Could not connect to SerpApi: {error}")

    data = response.json()

    # SerpApi puts an "error" key in the JSON when something is wrong
    # (bad API key, no credits left, ...)
    if "error" in data:
        raise SearchError(data["error"])

    if response.status_code != 200:
        raise SearchError(f"SerpApi returned status {response.status_code}")

    return data


def parse_organic_results(raw_json):
    """
    Take the raw SerpApi JSON and keep only the organic (natural) results.

    Ads are stored under "ads", "People also ask" under "related_questions", ...
    We only read "organic_results", so those other things are ignored.
    """
    organic = raw_json.get("organic_results", [])

    results = []
    for item in organic:
        results.append({
            "position": item.get("position", ""),
            "title": item.get("title", ""),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", ""),
        })
    return results


def results_to_json(query, results):
    """Convert the results into a nicely formatted JSON string."""
    data = {"query": query, "results": results}
    # ensure_ascii=False keeps Czech letters (č, ř, ž) readable in the file
    return json.dumps(data, ensure_ascii=False, indent=2)


def results_to_csv(results):
    """Convert the results into a CSV string (opens in Excel)."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["position", "title", "link", "snippet"])
    writer.writeheader()
    writer.writerows(results)
    return output.getvalue()


def search(query, api_key):
    """Helper that does both steps: fetch from Google and keep only organic results."""
    raw = fetch_google_results(query, api_key)
    return parse_organic_results(raw)

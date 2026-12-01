"""
app.py - the Flask web server.

It only handles web stuff (URLs, HTML, downloads).
The real work (calling Google via SerpApi) is done in search.py.
"""

import os

from dotenv import load_dotenv
from flask import Flask, Response, redirect, render_template, request

import search

# Read variables from the .env file (only used when running locally)
load_dotenv()

app = Flask(__name__)


def get_api_key():
    return os.environ.get("SERPAPI_KEY", "")


@app.route("/")
def index():
    """Home page: just the form with one input."""
    return render_template("index.html")


@app.route("/search")
def search_page():
    """Run the search and show the results in a table."""
    query = request.args.get("q", "").strip()
    if not query:
        return redirect("/")

    try:
        results = search.search(query, get_api_key())
    except search.SearchError as error:
        return render_template("index.html", query=query, error=str(error))

    return render_template("index.html", query=query, results=results)


@app.route("/download")
def download():
    """Return the results as a file the browser saves (JSON or CSV)."""
    query = request.args.get("q", "").strip()
    file_format = request.args.get("format", "json")

    if not query:
        return redirect("/")
    if file_format not in ("json", "csv"):
        return "Unknown format, use json or csv", 400

    try:
        results = search.search(query, get_api_key())
    except search.SearchError as error:
        return render_template("index.html", query=query, error=str(error))

    if file_format == "csv":
        content = search.results_to_csv(results)
        mimetype = "text/csv"
    else:
        content = search.results_to_json(query, results)
        mimetype = "application/json"

    # "attachment" tells the browser to download the file instead of showing it
    return Response(
        content,
        mimetype=mimetype,
        headers={"Content-Disposition": f"attachment; filename=results.{file_format}"},
    )


if __name__ == "__main__":
    # debug=True reloads the server automatically when you change the code
    app.run(debug=True)

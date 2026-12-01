# Google Search – organic results (page 1)

A small web app with one input. You type a keyword phrase and get the **organic**
(non-paid) results from Google's first page. You can download them as **JSON** or **CSV**.

**Live demo:** _add your Render URL here_

## How it works

1. `templates/index.html`: the page with one input. Submitting the form opens `/search?q=...`.
2. `app.py` (Flask): receives the request and calls `search.search(query, api_key)`.
3. `search.py`:
   - `fetch_google_results()` sends the query to **SerpApi**. SerpApi is a service that runs a real Google
     search and returns the whole results page as JSON. Scraping google.com directly from a server usually
     ends in a CAPTCHA, which is why the app uses it.
   - `parse_organic_results()` keeps only the `organic_results` part of that JSON. Ads (`ads`), "People also ask"
     and similar blocks are dropped. Each result has `position`, `title`, `link` and `snippet`.
   - `results_to_json()` / `results_to_csv()` turn the results into a downloadable file.
4. `/download?q=...&format=json|csv` returns that file with the `Content-Disposition: attachment` header,
   so the browser saves it to disk.

## Run locally

Requires Python 3.12 and a free API key from https://serpapi.com.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then put your SERPAPI_KEY into .env
python app.py                   # open http://localhost:5000
```

## Run the tests

```bash
pytest -v
```

The tests never call the real SerpApi. They use a fake response, so they are fast, free and repeatable.
- `tests/test_search.py`: only organic results are returned (ads are ignored), the fields and order are correct,
  the JSON and CSV output is correct (including Czech letters and commas).
- `tests/test_app.py`: the pages and downloads work, and errors are handled.

## Run with Docker Compose

```bash
copy .env.example .env          # put your key there
docker compose up --build       # open http://localhost:8000
```

## Deployment (Render.com)

New Web Service → connect the GitHub repo →
Build command: `pip install -r requirements.txt` →
Start command: `gunicorn app:app` →
Environment variable `SERPAPI_KEY`.

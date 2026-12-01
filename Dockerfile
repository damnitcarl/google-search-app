# Small official Python image
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (Docker caches this step if requirements don't change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the code
COPY . .

EXPOSE 8000

# gunicorn is a production web server for Python apps
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]

# syntax=docker/dockerfile:1
FROM python:3.11-slim

WORKDIR /app

# Install build dependencies for psycopg2-binary
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy package files
COPY pyproject.toml ./
COPY src/ ./src/

# Install the API package
RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["uvicorn", "sunday_album_api.main:app", "--host", "0.0.0.0", "--port", "8000"]

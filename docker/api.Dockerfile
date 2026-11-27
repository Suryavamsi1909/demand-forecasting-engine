FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
COPY config.yaml .
COPY src ./src
RUN useradd --create-home app
USER app
# Mount the model bundle at /app/artifacts (it is derived from M5 data, so it is not baked in).
ENV DFE_ARTIFACT_DIR=/app/artifacts/model-v1
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]

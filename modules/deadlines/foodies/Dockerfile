FROM python:3.12-slim
ENV SCOUT_DB_PATH=/home/scout/.data/scout.sqlite3 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 AWS_REGION=us-east-2
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt && useradd --create-home --uid 10001 scout
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng util-linux \
    && rm -rf /var/lib/apt/lists/*
COPY --chown=scout:scout backend/ backend/
USER scout
RUN mkdir -m 700 -p /home/scout/.data
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

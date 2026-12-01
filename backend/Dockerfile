FROM python:3.12-slim

WORKDIR /app

# Install system dependencies including Git CLI (FR-1.3)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Download spaCy lightweight model for offline NER
RUN python -m spacy download en_core_web_sm || true

# Copy backend source code and config
COPY app ./backend/app
COPY config ./backend/config

ENV PYTHONPATH=/app
ENV PORT=8000

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for better layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY config.yaml .
COPY src/ ./src/

# Create data directory for SQLite
RUN mkdir -p /app/data

ENV PORT=8000
ENV DATA_DIR=/app/data

EXPOSE 8000

CMD ["sh", "-c", "uvicorn src.server.app:app --host 0.0.0.0 --port ${PORT:-8000}"]

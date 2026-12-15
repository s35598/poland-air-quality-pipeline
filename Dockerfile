# Poland Air Quality Pipeline
# Multi-stage build for production deployment

FROM python:3.11-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# Production stage
FROM python:3.11-slim AS production

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY src/ src/
COPY dbt_project/ dbt_project/
COPY data/sample/ data/sample/
COPY pyproject.toml .

# Create data directories
RUN mkdir -p data/raw data/staging data/marts

# Install dbt packages
RUN cd dbt_project && dbt deps --profiles-dir .

# Default command: run the full pipeline
CMD ["python", "-m", "src.orchestration.cli", "run"]

# Dashboard stage
FROM production AS dashboard

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "src/dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

COPY etl_framework ./etl_framework
COPY jobs ./jobs
COPY sql ./sql
RUN pip install --no-cache-dir --no-deps .

ENV ETL_PROJECT_ROOT=/app

ENTRYPOINT ["etl"]
CMD ["--help"]

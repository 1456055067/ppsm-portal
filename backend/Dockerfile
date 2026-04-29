FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml ./
RUN pip install --upgrade pip && \
    pip install fastapi 'uvicorn[standard]' 'sqlalchemy>=2' alembic 'psycopg[binary]' \
        'pydantic>=2' pydantic-settings 'passlib[bcrypt]' 'bcrypt<4.1' email-validator \
        'python-jose[cryptography]' openpyxl cryptography httpx structlog python-multipart pytest

COPY . .

RUN useradd -ms /bin/bash app && chown -R app:app /app
USER app

EXPOSE 8000
ENV PYTHONPATH=/app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

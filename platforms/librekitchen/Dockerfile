FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/librekitchen
COPY pyproject.toml ./
COPY app ./app
COPY openfood_schemas ./openfood_schemas
COPY scripts ./scripts
COPY services ./services
RUN pip install --no-cache-dir .
COPY alembic.ini ./
COPY alembic ./alembic
USER 65534:65534
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

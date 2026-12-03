COMPOSE ?= $(if $(shell docker compose version 2>/dev/null),docker compose,docker-compose)
PYTHON ?= .venv/bin/python

.PHONY: install up down migrate check test seed seed-diets
install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -e '.[dev]'
up:
	$(COMPOSE) up --build --wait
down:
	$(COMPOSE) down
migrate:
	$(PYTHON) -m alembic upgrade head
check:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m mypy app/ services/
	$(PYTHON) -m pytest
test:
	$(PYTHON) -m pytest
seed:
	$(PYTHON) -m scripts.seed_m2

seed-diets:
	$(PYTHON) -m scripts.seed_m3_diets

.PHONY: seed-ops
seed-ops:
	$(PYTHON) -m scripts.seed_m4_ops

PYTHON ?= .venv/bin/python

.PHONY: venv format lint types test audit check

venv:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements-dev.txt

format:
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m ruff format .

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

types:
	$(PYTHON) -m mypy

test:
	$(PYTHON) -m pytest --cov

audit:
	$(PYTHON) -m pip_audit -r requirements.txt

check: lint types test

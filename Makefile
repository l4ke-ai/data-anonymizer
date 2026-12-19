PYTHON ?= .venv/bin/python
PII_BENCHMARK ?= $(HOME)/data/pii_benchmark/test.csv
NEREL ?= $(HOME)/data/nerel/NEREL-v1.1/test

.PHONY: venv format lint types test audit check eval

venv:
	uv venv --allow-existing .venv
	uv pip install --python $(PYTHON) -r requirements-dev.txt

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

# Оценка качества: зависимости из requirements-eval.txt, данные вне репо (eval/README.md).
eval:
	$(PYTHON) -m eval --pii-benchmark $(PII_BENCHMARK) --nerel $(NEREL) --out reports

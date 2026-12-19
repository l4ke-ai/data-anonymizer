PYTHON ?= .venv/bin/python
PII_BENCHMARK ?= $(HOME)/data/pii_benchmark/test.csv
NEREL ?= $(HOME)/data/nerel/NEREL-v1.1/test
RUNNE ?= $(HOME)/data/runne
COLLECTION3 ?= $(HOME)/data/collection3/Collection3
FACTRUEVAL ?= $(HOME)/data/factrueval/factRuEval-2016-master/testset
RU_PII_SYNTHETIC ?= $(HOME)/data/hf/sanorian
PII_SYNTHETIC_RU ?= $(HOME)/data/hf/alrosait/synthetic_pii.jsonl
COURTS ?= $(HOME)/data/hf/courts/data/train.parquet
MILITARY ?= $(HOME)/data/hf/solyanka/9111_questions_qa.parquet

.PHONY: venv format lint types test audit check eval eval-dialogues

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
	$(PYTHON) -m eval --pii-benchmark $(PII_BENCHMARK) --nerel $(NEREL) \
		--runne $(RUNNE) --collection3 $(COLLECTION3) --factrueval $(FACTRUEVAL) \
		--ru-pii-synthetic $(RU_PII_SYNTHETIC) --pii-synthetic-ru $(PII_SYNTHETIC_RU) \
		--military $(MILITARY) --courts $(COURTS) \
		--reuse-detectors --out reports

eval-dialogues:
	$(PYTHON) -m eval.dialogues --out reports

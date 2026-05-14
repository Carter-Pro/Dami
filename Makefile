.PHONY: test test-unit test-model test-e2e test-benchmark test-all coverage lint

PYTHON := . .venv/bin/activate && PYTHONPATH=. python

test:
	$(PYTHON) -m pytest tests/unit/ -v

test-unit:
	$(PYTHON) -m pytest tests/unit/ -v

test-model:
	$(PYTHON) -m pytest tests/ -v -m model

test-e2e:
	$(PYTHON) -m pytest tests/ -v -m e2e

test-benchmark:
	$(PYTHON) -m pytest tests/benchmark/ -v -m benchmark

test-integration:
	$(PYTHON) -m pytest tests/ -v -m integration

test-all:
	$(PYTHON) -m pytest tests/ -v

coverage:
	$(PYTHON) -m pytest tests/unit/ -v --cov=voice_core/src --cov-report=term --cov-report=html

coverage-full:
	$(PYTHON) -m pytest tests/ -v --cov=voice_core/src --cov-report=term --cov-report=html -m "not model"

lint:
	$(PYTHON) -m ruff check voice_core/src/

PYTHON ?= python3
VENV ?= .venv

.PHONY: venv install install-dev run test lint format docker-build forge-build forge-test ci-local

venv:
	$(PYTHON) -m venv $(VENV)

install: venv
	. $(VENV)/bin/activate && python -m pip install --upgrade pip && pip install -r requirements.txt

install-dev: venv
	. $(VENV)/bin/activate && python -m pip install --upgrade pip && pip install -r requirements-dev.txt

run:
	. $(VENV)/bin/activate && python -m app.main

test:
	. $(VENV)/bin/activate && pytest

lint:
	. $(VENV)/bin/activate && ruff check app tests scripts
	. $(VENV)/bin/activate && ruff format --check app tests scripts

format:
	. $(VENV)/bin/activate && ruff format app tests scripts

docker-build:
	docker build -t decentralized-logging-service .

forge-build:
	forge build

forge-test:
	forge test -vv

ci-local:
	. $(VENV)/bin/activate && python -m compileall app tests scripts
	. $(VENV)/bin/activate && ruff check app tests scripts
	. $(VENV)/bin/activate && ruff format --check app tests scripts
	. $(VENV)/bin/activate && pytest
	forge build
	forge test -vv

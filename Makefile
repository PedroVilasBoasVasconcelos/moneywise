VENV := .venv
.DEFAULT_GOAL := help

ifeq ($(OS),Windows_NT)
PYTHON ?= py -3
PY := $(VENV)/Scripts/python.exe
else
PYTHON ?= python3
PY := $(VENV)/bin/python
endif

.PHONY: help install run backend-dev backend-migrate test backend-test \
	frontend-test install-browsers docker-up docker-down docker-logs docker-check check

help:
	@echo MoneyWise - available targets:
	@echo   install           Install Python and Node dependencies
	@echo   run               Install dependencies and run the Flask application
	@echo   backend-dev       Run the Flask development server
	@echo   backend-migrate   Apply database migrations
	@echo   backend-test      Run backend unit and integration tests
	@echo   frontend-test     Run Playwright end-to-end tests
	@echo   install-browsers  Install Chromium for Playwright
	@echo   docker-up         Build and start the complete Docker Compose stack
	@echo   docker-down       Stop the Docker Compose stack
	@echo   docker-logs       Follow Docker Compose service logs
	@echo   docker-check      Validate the Docker Compose configuration
	@echo   check             Run backend and end-to-end tests (app must be running)

install: $(PY)
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt
	npm ci

$(PY):
	$(PYTHON) -m venv $(VENV)

run: install
	$(PY) app.py

backend-dev:
	$(PY) app.py

backend-migrate:
	$(PY) -m flask --app app.py db upgrade

test: backend-test

backend-test:
	$(PY) -m pytest

frontend-test:
	npm run test:e2e

install-browsers:
	npx playwright install chromium

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

docker-check:
	docker compose config --quiet

check: backend-test frontend-test

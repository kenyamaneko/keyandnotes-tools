.PHONY: test-without-infrastructure

VENV_DIRECTORY := .venv
VENV_PYTHON := $(VENV_DIRECTORY)/bin/python

test-without-infrastructure:
	python3 -m venv $(VENV_DIRECTORY)
	$(VENV_PYTHON) -m pip install -r requirements-dev.txt
	npm ci
	npm run build:css
	$(VENV_PYTHON) -m playwright install --with-deps chromium
	$(VENV_PYTHON) -m pytest

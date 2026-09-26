.DEFAULT_GOAL := help
export UV_PROJECT_ENVIRONMENT := $(CURDIR)/build/venv
export MYPY_CACHE_DIR := $(CURDIR)/build/mypy
RUN := env -u VIRTUAL_ENV uv run --locked

.PHONY: help lint test build ci
help:
	@printf '%s\n' 'make lint | test | build | ci'
lint:
	$(RUN) ruff check src tests
	$(RUN) ruff format --check src tests
	$(RUN) mypy src
test:
	$(RUN) pytest -q -o cache_dir=build/pytest
build:
	uv build --out-dir build/dist
ci: lint test build

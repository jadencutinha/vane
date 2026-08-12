.PHONY: help install fmt lint type test check smoke clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install: ## Create a venv and install the package with dev extras
	python3 -m venv .venv
	./.venv/bin/pip install --upgrade pip
	./.venv/bin/pip install -e ".[dev]"
	@echo "Done. Activate with: source .venv/bin/activate"

fmt: ## Auto-format the code
	ruff format .
	ruff check --fix .

lint: ## Lint (no changes)
	ruff check .
	ruff format --check .

type: ## Type-check
	mypy

test: ## Run tests
	pytest

check: lint type test ## Run everything CI runs

smoke: ## Run the end-to-end broker smoke test (needs a .env)
	vane smoke

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage build dist *.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

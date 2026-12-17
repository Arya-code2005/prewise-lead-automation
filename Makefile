.PHONY: run test lint

run:
	python -m uvicorn app.main:app --reload

test:
	python -m pytest -v

lint:
	python -m ruff check .

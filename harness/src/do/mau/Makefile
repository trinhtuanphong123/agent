.PHONY: check migration

check:
	ruff check .
	mypy src
	pytest -q

# usage: make migration NAME=short_name
migration:
	python3 tools/make_migration.py "$(NAME)"

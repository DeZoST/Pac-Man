.PHONY: install run debug clean lint lint-strict

install:
	pip install --break-system-packages -r requirements.txt 2>/dev/null || pip install --break-system-packages mazegenerator-00001/mazegenerator-2.1.0-py3-none-any.whl
	pip install --break-system-packages flake8 mypy

run:
	PYTHONPATH=src python3 pac-man.py config/config.json

debug:
	PYTHONPATH=src python3 -m pdb pac-man.py config/config.json

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -f highscores.json

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict
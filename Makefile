.PHONY: audit all web test

PYTHON ?= python

audit:
	$(PYTHON) scripts/audit_models.py

all:
	$(PYTHON) scripts/build_web_data.py
	$(PYTHON) eval/run_all.py --split test --from-cache
	$(PYTHON) scripts/make_readme_tables.py

web:
	cd web && npm run build

test:
	$(PYTHON) -m pytest -q

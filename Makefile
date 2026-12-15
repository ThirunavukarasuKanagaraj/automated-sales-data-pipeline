.PHONY: install db data api run incremental reports test

install:
	pip install -r requirements.txt

db:            ## start MySQL in Docker
	docker compose up -d

data:          ## generate ~120k random sales rows (CSV + API json)
	python -m src.generate_data --rows 120000

api:           ## start the mock REST API on :8000
	python -m src.mock_api

run:           ## run the ETL (first run = full load)
	python -m src.pipeline

incremental:   ## create a small new batch, then run ETL again
	python -m src.generate_data --new-batch 500
	python -m src.pipeline

reports:       ## run the analytical SQL and write CSVs to reports/
	python -m src.reports

test:
	pytest -q

.PHONY: setup data run test clean
setup:
	pip install -r requirements.txt && pip install -e .
data:
	python scripts/generate_synthetic_data.py
run:
	python -m pipeline.run_pipeline
test:
	pytest tests/ --cov=pipeline --cov-report=term-missing
clean:
	rm -rf data/bronze data/raw/*.csv warehouse.duckdb* models mlruns docs/*.png

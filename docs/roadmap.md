# Roadmap

Ready-to-paste GitHub Issues that mirror the project plan. Each can be opened as
an issue (title + body) to demonstrate issue-based, Agile-style task tracking.

---

### 1. feat(spark): add optional PySpark path for Bronze → Silver
**Body:** Provide a PySpark implementation of the Bronze→Silver transform alongside the pandas path, selectable via an env flag, to demonstrate distributed-compute fluency for larger volumes. Acceptance: same Pandera contracts pass on Spark output; documented in `docs/architecture.md`.
**Labels:** enhancement, spark

### 2. feat(ml): tune churn model and lift AUC
**Body:** Add hyperparameter search (GridSearchCV / Optuna), feature selection, and threshold calibration. Log experiments to MLflow and compare runs. Acceptance: AUC improvement documented in `notebooks/03_model_card.ipynb` with before/after.
**Labels:** enhancement, ml

### 3. feat(quality): add Great Expectations checkpoints
**Body:** Complement Pandera with Great Expectations suites for Silver and Gold, generating a data-quality report artifact. Acceptance: checkpoint runs in CI and fails the build on contract violations.
**Labels:** enhancement, data-quality

### 4. feat(orchestration): wrap pipeline in an Airflow DAG
**Body:** Convert `run_pipeline.py` into an Airflow DAG with task-level retries, SLAs, and dependencies, to demonstrate orchestration beyond a sequential driver. Acceptance: DAG runs locally via `airflow dags test`.
**Labels:** enhancement, orchestration

### 5. feat(snowflake): add Snowpark version of the Gold transform
**Body:** Implement the Customer 360 build using Snowpark DataFrames as an alternative to raw SQL, showcasing Snowflake-native Python. Acceptance: produces identical `GOLD.CUSTOMER_360` row counts.
**Labels:** enhancement, snowflake

### 6. docs: record a 3-minute walkthrough video
**Body:** Record a short Loom walking through problem → architecture → results, linked from the README, to make the project instantly graspable for recruiters.
**Labels:** documentation

### 7. ci: add ruff + mypy to the CI workflow
**Body:** Add linting (ruff) and type checking (mypy) steps to `.github/workflows/ci.yml` to enforce the clean-code bar described in the README. Acceptance: CI fails on lint/type errors.
**Labels:** ci, code-quality

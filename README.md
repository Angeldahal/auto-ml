# auto-ml MVP

This repository contains a minimal-yet-solid auto-ml skeleton.

## Structure

- `data/raw/` — put your input dataset(s) here (immutable after ingestion)
- `data/working/` — temporary intermediate artifacts during runs
- `data/processed/` — cached post-transform datasets (optional in MVP)
- `auto-ml/configs/default.yaml` — main config (dataset, target, metrics, budget, etc.)
- `auto-ml/runmeta/` — per-run metadata snapshots (JSON/CSV)
- `auto-ml/leaderboards/` — ranked CV results per run
- `auto-ml/artifacts/` — non-model artifacts (e.g., CV indices)
- `auto-ml/logs/` — plain-text logs for each run
- `models/staging/` and `models/production/` — model artifacts
- `reports/runs/` — human-readable run summaries
- `reports/assets/flow_mvp.txt` — ASCII flow diagram (MVP pipeline)

## Config

Edit `auto-ml/configs/default.yaml`:
- `dataset.path` — path to your CSV/Parquet
- `dataset.target` — name of target column
- `dataset.problem_type` — classification/regression
- `metric.primary` — primary metric to optimize
- `split.strategy` — kfold/stratified_kfold/time_series_blocked
- `search.model_families` — which algorithms to consider
- `budget.wall_clock_minutes` — soft time budget

## Reproducibility

Set `split.random_seed` in the config. Avoid hard-coding seeds elsewhere.

## Flow

See `reports/assets/flow_mvp.txt` for the step-by-step pipeline.

## Next Steps

- Implement Story 2 (Ingestion & Schema Analysis)
- Implement Story 3 (Leakage-safe Preprocessing)
- Implement Story 4 (Baseline)
- Implement Story 5–6 (Model search + Leaderboard)

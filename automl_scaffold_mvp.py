#!/usr/bin/env python3
"""
Scaffold an auto-ml MVP project skeleton:
- Directories: /data (/raw, /working, /processed), /auto-ml, /models, /reports
- Config file: /auto-ml/configs/default.yaml
- Flow diagram: /reports/assets/flow_mvp.txt
- README.md and .gitignore

Idempotent: safe to run multiple times; won't overwrite existing files unless --force.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from datetime import datetime

DIRS = [
    "data/raw",
    "data/working",
    "data/processed",
    "auto-ml/configs",
    "auto-ml/runmeta",
    "auto-ml/leaderboards",
    "auto-ml/artifacts",
    "auto-ml/logs",
    "models/staging",
    "models/production",
    "reports/runs",
    "reports/assets",
]

DEFAULT_CONFIG = """# auto-ml MVP Config (v1)
dataset:
  path: "data/raw/sample.csv"        # change to your dataset
  format: "csv"                      # csv | parquet
  target: "target"                   # name of target column
  problem_type: "classification"     # classification | regression
  index_column: null                 # optional
  timestamp_column: null             # optional (enables time-aware split)

metric:
  primary: "roc_auc"                 # cls: roc_auc|pr_auc|f1|accuracy|log_loss ; reg: rmse|mae|r2
  secondary: ["accuracy"]            # tie-breakers (optional)

split:
  strategy: "stratified_kfold"       # kfold | stratified_kfold | time_series_blocked
  n_folds: 3
  random_seed: 42

search:
  model_families: ["linear", "random_forest", "gradient_boosting"]  # MVP scope
  max_trials: 20
  early_stop: false

budget:
  wall_clock_minutes: 30
  max_parallel: 1

constraints:
  max_inference_latency_ms: null
  max_model_size_mb: null

output:
  run_name: null                     # optional label; otherwise use run_id
  report_format: "md"                # md | html
  paths: {}                          # optional overrides for output directories
"""

FLOW_ASCII = r"""auto-ml MVP — Flow Diagram (ASCII)

[Start Run]
   |
   V
[Load Config]
   |
   V
[Dataset Ingestion]
  - Read data/raw file(s)
  - Compute dataset fingerprint (sha256)
  - Infer schema (numeric/categorical/datetime/text)
  - Profile (rows, cols, missing%, target balance)
  -> Save run meta (auto-ml/runmeta/RUN__<id>.json)
   |
   V
[Split Planner]
  - Select strategy (kfold/stratified/time-aware)
  - Generate fold indices
  -> Save CV indices (auto-ml/artifacts/CV__<id>.json)
   |
   V
[Preprocessing Graph]
  - numeric: impute + scale (fit on train folds only)
  - categorical: rare-bucket + encode (fit on train)
  - datetime: simple extracts (optional MVP)
   |
   V
[Baseline Evaluation]
  - Train naive baseline (mean/majority)
  - Record CV metrics
  -> Update leaderboard
   |
   V
[Model Search (bounded)]
  - For each model family:
      * iterate small hyperparam grid
      * per trial:
          - fit transforms on train-fold
          - train model on train-fold
          - eval on val-fold
          - log metrics + params
  - Aggregate CV means/stds
  -> Update leaderboard
   |
   V
[Select Winner]
  - Rank by primary metric (+ secondary, constraints)
  - Snapshot winner family + params
   |
   V
[Finalize & Package]
  - Refit transforms on full train set
  - Train final model with chosen params
  - Package artifact (transforms + model + metadata)
  -> models/staging/MODEL__<id>.(pkl|bin)
   |
   V
[Report Generation]
  - Collate config, profile, CV scheme, leaderboard, winner summary
  -> reports/runs/REPORT__<id>.(md|html)
   |
   V
[End Run]

LEAKAGE RULE: Any transform "fit" must be done ONLY on training folds, never on full data before CV.
"""

README = """# auto-ml MVP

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
"""

GITIGNORE = """# Python
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.so
.venv/
venv/
env/
.env

# Data & outputs (keep raw; ignore large intermediates by default)
data/working/
data/processed/
auto-ml/runmeta/
auto-ml/leaderboards/
auto-ml/artifacts/
auto-ml/logs/
models/staging/
models/production/
reports/runs/

# OS/editor noise
.DS_Store
Thumbs.db
.idea/
.vscode/
*.swp
"""

def write_file(path: Path, content: str, force: bool = False):
    if path.exists() and not force:
        return False  # skipped
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True  # wrote

def touch_keep(dir_path: Path):
    (dir_path / ".keep").write_text("", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description="Scaffold auto-ml MVP skeleton")
    ap.add_argument("--project-root", type=str, default=".", help="Root directory to scaffold")
    ap.add_argument("--force", action="store_true", help="Overwrite existing files if present")
    args = ap.parse_args()

    root = Path(args.project_root).resolve()
    created_dirs = []
    for d in DIRS:
        p = root / d
        p.mkdir(parents=True, exist_ok=True)
        touch_keep(p)
        created_dirs.append(str(p.relative_to(root)))

    # Files
    wrote = {}
    wrote["auto-ml/configs/default.yaml"] = write_file(root / "auto-ml/configs/default.yaml", DEFAULT_CONFIG, args.force)
    wrote["reports/assets/flow_mvp.txt"] = write_file(root / "reports/assets/flow_mvp.txt", FLOW_ASCII, args.force)
    wrote["README.md"] = write_file(root / "README.md", README, args.force)
    wrote[".gitignore"] = write_file(root / ".gitignore", GITIGNORE, args.force)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{stamp}] auto-ml MVP skeleton ready at: {root}")
    print("\nDirectories created/ensured:")
    for d in created_dirs:
        print(f"  - {d}")
    print("\nFiles written (True=wrote, False=skipped because exists):")
    for rel, ok in wrote.items():
        print(f"  - {rel}: {ok}")

if __name__ == "__main__":
    main()

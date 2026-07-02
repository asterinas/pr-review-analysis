# Asterinas PR Review Analysis

Tooling to collect, analyze, and summarize the code review history of
[asterinas/asterinas](https://github.com/asterinas/asterinas).
The distilled best practices (see [`summary.md`](summary.md)) are part of the
effort to develop comprehensive code style guidelines for the Asterinas project.

## Dataset

A pre-collected snapshot of the dataset (2,213 PRs) is available on the
[`dataset_20260701`](https://github.com/asterinas/pr-review-analysis/tree/dataset_20260701)
branch. To use it locally:

```bash
git fetch origin dataset_20260701
git checkout dataset_20260701 -- dataset/ analysis.json summary.json summary.md
```

This lets you skip the collection step and jump straight to analysis or
browsing.

## Prerequisites

- Python 3.10+
- [GitHub CLI (`gh`)](https://cli.github.com/) — authenticated with access to
  the `asterinas/asterinas` repository

## Usage

### 1. Collect PR review data

```bash
python collect.py          # fetch all PRs (takes a while)
python collect.py 50       # dry-run: fetch the first 50 PRs only
```

This saves one JSON file per PR (with reviews and inline comments) into the
`dataset/` directory.

### 2. Analyze the dataset

```bash
python analyze.py
```

Reads `dataset/*.json`, classifies comments by theme using keyword/pattern
matching, and writes `analysis.json`.

### 3. Summarize

`summary.json` and `summary.md` are produced from `analysis.json` as a
separate step (not automated by the scripts above). `summary.md` is the
final human-readable document organizing best practices by theme with
representative examples from real reviews.

## Repository layout

```
.
├── README.md
├── collect.py          # Step 1 — fetch PR reviews via GitHub API
├── analyze.py          # Step 2 — classify comments into themes
├── dataset/            # Raw per-PR JSON files (gitignored on main)
├── analysis.json       # Theme analysis output (gitignored on main)
├── summary.json        # Intermediate summary (gitignored on main)
└── summary.md          # Final human-readable best-practices document
```

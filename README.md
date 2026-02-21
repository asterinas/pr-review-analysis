# Asterinas PR Review Analysis

Tooling to collect, analyze, and summarize the code review history of
[asterinas/asterinas](https://github.com/asterinas/asterinas).
The distilled best practices inform the project's
[style guidelines](https://asterinas.github.io/book/to-contribute/style-guidelines/).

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

### 3. Generate a human-readable summary

The analysis is further distilled into `summary.json` and the final
`summary.md` — a Markdown document organizing best practices by theme with
representative examples from real reviews.

## Repository layout

```
.
├── README.md
├── collect.py          # Step 1 — fetch PR reviews via GitHub API
├── analyze.py          # Step 2 — classify comments into themes
├── dataset/            # Raw per-PR JSON files (gitignored)
├── analysis.json       # Theme analysis output (gitignored)
├── summary.json        # Intermediate summary (gitignored)
└── summary.md          # Final human-readable best-practices document
```

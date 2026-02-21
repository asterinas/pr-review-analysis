#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect PR review history from the Asterinas GitHub repository."""

import json
import os
import subprocess
import sys

REPO = "asterinas/asterinas"
DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")


def run_gh(args: list[str]) -> str:
    """Run a gh CLI command and return stdout."""
    result = subprocess.run(
        ["gh"] + args,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"gh command failed: {result.stderr.strip()}")
    return result.stdout


def gh_api_paginated(endpoint: str) -> list[dict]:
    """Fetch all pages from a GitHub REST API endpoint via gh."""
    items = []
    page = 1
    while True:
        sep = "&" if "?" in endpoint else "?"
        url = f"{endpoint}{sep}per_page=100&page={page}"
        raw = run_gh(["api", url])
        page_items = json.loads(raw)
        if not isinstance(page_items, list):
            # Single object response (shouldn't happen for these endpoints)
            return [page_items]
        items.extend(page_items)
        if len(page_items) < 100:
            break
        page += 1
    return items


def list_all_prs() -> list[dict]:
    """Fetch all PR metadata using gh pr list."""
    raw = run_gh([
        "pr", "list",
        "--repo", REPO,
        "--state", "all",
        "--limit", "99999",
        "--json", "number,title,url,author,state,createdAt,mergedAt",
    ])
    return json.loads(raw)


def fetch_reviews(pr_number: int) -> list[dict]:
    """Fetch reviews for a PR."""
    return gh_api_paginated(f"repos/{REPO}/pulls/{pr_number}/reviews")


def fetch_review_comments(pr_number: int) -> list[dict]:
    """Fetch inline review comments for a PR."""
    return gh_api_paginated(f"repos/{REPO}/pulls/{pr_number}/comments")


def assemble_pr(pr_meta: dict, reviews: list[dict], comments: list[dict]) -> dict:
    """Assemble the final JSON structure for a PR."""
    # Group comments by pull_request_review_id
    comments_by_review: dict[int, list[dict]] = {}
    for c in comments:
        rid = c.get("pull_request_review_id")
        if rid is not None:
            comments_by_review.setdefault(rid, []).append({
                "path": c.get("path"),
                "line": c.get("line") or c.get("original_line"),
                "diff_hunk": c.get("diff_hunk"),
                "body": c.get("body"),
            })

    assembled_reviews = []
    for r in reviews:
        assembled_reviews.append({
            "reviewer": r.get("user", {}).get("login", ""),
            "state": r.get("state", ""),
            "submitted_at": r.get("submitted_at", ""),
            "body": r.get("body", ""),
            "comments": comments_by_review.get(r.get("id"), []),
        })

    author = pr_meta.get("author", {})
    author_login = author.get("login", "") if isinstance(author, dict) else str(author)

    return {
        "number": pr_meta["number"],
        "title": pr_meta.get("title", ""),
        "url": pr_meta.get("url", ""),
        "author": author_login,
        "state": pr_meta.get("state", ""),
        "created_at": pr_meta.get("createdAt", ""),
        "merged_at": pr_meta.get("mergedAt"),
        "reviews": assembled_reviews,
    }


def main():
    limit = None
    if len(sys.argv) > 1:
        limit = int(sys.argv[1])
        print(f"Dry-run mode: processing first {limit} PRs only")

    os.makedirs(DATASET_DIR, exist_ok=True)

    print("Fetching PR list...")
    prs = list_all_prs()
    prs.sort(key=lambda p: p["number"])
    total = len(prs)
    print(f"Found {total} PRs")

    if limit:
        prs = prs[:limit]
        total_to_process = limit
    else:
        total_to_process = total

    saved = 0
    skipped = 0

    for i, pr in enumerate(prs, 1):
        num = pr["number"]
        try:
            reviews = fetch_reviews(num)
            comments = fetch_review_comments(num)
        except RuntimeError as e:
            print(f"[{i}/{total_to_process}] PR #{num} — error: {e}", file=sys.stderr)
            continue

        if not reviews:
            skipped += 1
            print(f"[{i}/{total_to_process}] PR #{num} — no reviews, skipping")
            continue

        assembled = assemble_pr(pr, reviews, comments)
        filename = f"{num:04d}.json"
        filepath = os.path.join(DATASET_DIR, filename)
        with open(filepath, "w") as f:
            json.dump(assembled, f, indent=2, ensure_ascii=False)
            f.write("\n")

        n_reviews = len(assembled["reviews"])
        n_comments = sum(len(r["comments"]) for r in assembled["reviews"])
        saved += 1
        print(f"[{i}/{total_to_process}] PR #{num} — {n_reviews} reviews, {n_comments} comments")

    print(f"\nDone. Saved {saved} PRs, skipped {skipped} with no reviews.")


if __name__ == "__main__":
    main()

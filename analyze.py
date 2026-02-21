#!/usr/bin/env python3
"""
Analyze the Asterinas PR review dataset to extract best practices,
conventions, themes, and idiomatic patterns.

Outputs a structured JSON file with themes, descriptions, and examples.
"""

import json
import glob
import os
import re
from collections import Counter, defaultdict

DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis.json")


def load_all_comments():
    """Load all inline review comments with their context."""
    files = sorted(glob.glob(os.path.join(DATASET_DIR, "*.json")))
    comments = []
    review_level = []  # top-level review bodies

    for f in files:
        d = json.load(open(f))
        pr_num = d["number"]
        pr_title = d["title"]

        for r in d["reviews"]:
            reviewer = r["reviewer"]
            review_state = r["state"]

            if r["body"].strip():
                review_level.append({
                    "pr": pr_num,
                    "pr_title": pr_title,
                    "reviewer": reviewer,
                    "state": review_state,
                    "body": r["body"].strip(),
                })

            for c in r["comments"]:
                if c["body"].strip():
                    comments.append({
                        "pr": pr_num,
                        "pr_title": pr_title,
                        "reviewer": reviewer,
                        "review_state": review_state,
                        "path": c.get("path", ""),
                        "line": c.get("line"),
                        "diff_hunk": c.get("diff_hunk", ""),
                        "body": c["body"].strip(),
                    })

    return comments, review_level


# ---------------------------------------------------------------------------
# Theme detection via keyword/pattern matching
# ---------------------------------------------------------------------------

# Each theme: (name, description, list of (pattern, weight) tuples)
# Patterns are applied case-insensitively to comment bodies.
THEME_PATTERNS = {
    "naming_conventions": {
        "description": "Naming conventions for variables, functions, types, and modules",
        "patterns": [
            (r"\brename\b", 1),
            (r"\bnaming\b", 2),
            (r"\bname\b.*\b(better|clearer|more descriptive|misleading|confusing)\b", 2),
            (r"\bsnake[_\s]?case\b", 2),
            (r"\bcamel[_\s]?case\b", 2),
            (r"\b(variable|function|method|type|struct|enum|module)\s+name\b", 2),
            (r"(?:should|could|can)\s+(?:we\s+)?(?:rename|call)\b", 2),
            (r"\bHow about\b.*\bname\b", 2),
            (r"\babbreviat", 2),
        ],
    },
    "error_handling": {
        "description": "Error handling patterns, Result/Option usage, and error propagation",
        "patterns": [
            (r"\bunwrap\b", 2),
            (r"\berror handling\b", 3),
            (r"\bResult\b.*\b(return|propagat|handle)\b", 2),
            (r"\bOption\b.*\b(return|unwrap|handle)\b", 1),
            (r"\b(expect|panic)\b", 1),
            (r"\?\s*;", 1),
            (r"\bErr\(", 1),
            (r"\berror\s*(type|message|variant)\b", 2),
            (r"\b(bail|anyhow|thiserror)\b", 1),
            (r"\bunwrap_or\b", 2),
            (r"\berror\b.*\b(context|meaningful)\b", 2),
        ],
    },
    "visibility_encapsulation": {
        "description": "Visibility modifiers, encapsulation, and API surface control",
        "patterns": [
            (r"\bpub\s*\(\s*crate\s*\)", 3),
            (r"\bpub\(crate\)", 3),
            (r"\bpub\(super\)", 3),
            (r"\bvisib", 3),
            (r"\bpublic\b.*\b(api|interface|expose)\b", 2),
            (r"\bprivate\b", 1),
            (r"\bexpose\b", 1),
            (r"\bencapsulat", 3),
            (r"\b(internal|external)\s+(api|interface)\b", 2),
        ],
    },
    "documentation_comments": {
        "description": "Documentation, doc comments, and code comments",
        "patterns": [
            (r"\bdoc\s*comment", 3),
            (r"\bdocument", 2),
            (r"\b///", 2),
            (r"\bcomment\b", 1),
            (r"\bTODO\b", 1),
            (r"\bFIXME\b", 1),
            (r"\bexplain", 1),
            (r"\bdoc(s)?\b", 1),
            (r"\bREADME\b", 1),
            (r"\bdescription\b.*\b(add|miss|need)\b", 1),
        ],
    },
    "unsafe_code": {
        "description": "Usage and review of unsafe code blocks and FFI",
        "patterns": [
            (r"\bunsafe\b", 3),
            (r"\bsafety\s*(comment|invariant|requirement|guarantee|proof)\b", 3),
            (r"\bsound(ness)?\b", 2),
            (r"\bFFI\b", 2),
            (r"\braw\s+pointer\b", 2),
            (r"\bUB\b", 2),
            (r"\bundefined\s+behavio", 2),
            (r"\bSAFETY\b", 3),
            (r"\bmiri\b", 2),
        ],
    },
    "type_system_generics": {
        "description": "Type system usage, generics, trait bounds, and type design",
        "patterns": [
            (r"\btrait\s+bound", 3),
            (r"\bgeneric", 2),
            (r"\btype\s+alias", 2),
            (r"\bwhere\s+clause", 2),
            (r"\bimpl\s+Trait\b", 2),
            (r"\bdyn\s+Trait\b", 2),
            (r"\b(phantom|marker)\s*type\b", 2),
            (r"\btype\s+parameter\b", 2),
            (r"\bassociated\s+type\b", 2),
            (r"\bFrom\b.*\bInto\b", 1),
            (r"\bnewtype\b", 3),
            (r"\btype\s+safety\b", 2),
        ],
    },
    "code_structure_organization": {
        "description": "Module structure, file organization, and code layout",
        "patterns": [
            (r"\bmodule\b.*\b(split|move|separate|reorganiz|restructur)\b", 3),
            (r"\bfile\b.*\b(split|move|separate|reorganiz)\b", 2),
            (r"\brefactor\b", 1),
            (r"\breorganiz", 2),
            (r"\b(move|extract)\b.*\b(to|into)\b.*\b(module|file|function|method)\b", 2),
            (r"\bmod\.rs\b", 2),
            (r"\bcode\s+(organization|structure|layout)\b", 3),
            (r"\b(separate|split)\s+(file|module|concern)\b", 2),
        ],
    },
    "performance": {
        "description": "Performance considerations, allocations, and efficiency",
        "patterns": [
            (r"\bperformance\b", 3),
            (r"\ballocat", 2),
            (r"\bclone\b.*\b(unnecess|avoid|remov)\b", 2),
            (r"\bcopy\b.*\b(unnecess|avoid|extra)\b", 2),
            (r"\boverhead\b", 2),
            (r"\boptimiz", 2),
            (r"\befficient\b", 2),
            (r"\bbenchmark\b", 2),
            (r"\block\s*(contention|granularity|scope)\b", 2),
            (r"\bcache\b", 1),
            (r"\bO\(\w+\)", 2),
            (r"\b(hot\s+path|fast\s+path|critical\s+path)\b", 3),
            (r"\bzero[_\s]copy\b", 3),
        ],
    },
    "concurrency_synchronization": {
        "description": "Concurrency patterns, locking, atomics, and synchronization",
        "patterns": [
            (r"\b(Mutex|RwLock|SpinLock)\b", 2),
            (r"\block\b.*\b(order|hold|scope|drop)\b", 2),
            (r"\bdeadlock\b", 3),
            (r"\brace\s+condition\b", 3),
            (r"\batomic\b", 2),
            (r"\bconcurren", 2),
            (r"\bsynchroniz", 2),
            (r"\b(Arc|Weak)\b.*\b(clone|reference)\b", 1),
            (r"\bthread[_\s]?safe", 2),
            (r"\bSend\b.*\bSync\b", 2),
        ],
    },
    "api_design": {
        "description": "API design, function signatures, and interface ergonomics",
        "patterns": [
            (r"\bAPI\b", 2),
            (r"\binterface\b", 1),
            (r"\bsignature\b", 2),
            (r"\b(parameter|argument)\b.*\b(type|order|name)\b", 2),
            (r"\breturn\s+type\b", 2),
            (r"\b(builder|fluent)\s+pattern\b", 3),
            (r"\bergonomic\b", 3),
            (r"\bbreaking\s+change\b", 3),
            (r"\bbackward[s]?\s+compat", 3),
            (r"\bconsist(ent|ency)\b.*\b(api|interface)\b", 2),
        ],
    },
    "testing": {
        "description": "Testing practices, test coverage, and test design",
        "patterns": [
            (r"\btest\b", 1),
            (r"\bunit\s+test\b", 3),
            (r"\bintegration\s+test\b", 3),
            (r"\b#\[test\]", 2),
            (r"\bassert", 1),
            (r"\btest\s+case\b", 2),
            (r"\bcoverage\b", 2),
            (r"\bedge\s+case\b", 2),
            (r"\bregression\b", 2),
            (r"\bmock\b", 2),
        ],
    },
    "rust_idioms": {
        "description": "Idiomatic Rust patterns, iterator usage, and language features",
        "patterns": [
            (r"\bidiomatic\b", 3),
            (r"\biterator\b", 2),
            (r"\b(map|filter|fold|collect|flat_map|and_then)\b", 1),
            (r"\b(if let|while let|let else)\b", 2),
            (r"\bmatch\b.*\b(arm|pattern|exhaust)\b", 2),
            (r"\blifetime\b", 2),
            (r"\bborrow\b", 1),
            (r"\bownership\b", 2),
            (r"\b(clippy|rustfmt)\b", 2),
            (r"\b(impl|From|Into|TryFrom|TryInto|Display|Debug)\b", 1),
            (r"\bderive\b", 1),
            (r"\bclosure\b", 1),
            (r"\b(Cow|Box|Rc|Arc)\b", 1),
        ],
    },
    "code_simplification": {
        "description": "Simplification, reducing complexity, and removing redundancy",
        "patterns": [
            (r"\bsimplif", 3),
            (r"\bredundant\b", 3),
            (r"\bunnecessar", 3),
            (r"\bremove\b.*\b(this|the|unused)\b", 1),
            (r"\bclean\s*up\b", 2),
            (r"\bDRY\b", 3),
            (r"\bduplicate\b", 2),
            (r"\b(complex|complicated)\b", 1),
            (r"\btoo\s+(much|many|complex|long)\b", 2),
            (r"\bverbose\b", 2),
        ],
    },
    "correctness_bugs": {
        "description": "Correctness issues, potential bugs, and logic errors",
        "patterns": [
            (r"\bbug\b", 2),
            (r"\bcorrect(ness)?\b", 1),
            (r"\boverflow\b", 2),
            (r"\boff[_\s]by[_\s]one\b", 3),
            (r"\bedge\s+case\b", 2),
            (r"\bcorner\s+case\b", 2),
            (r"\brace\b", 2),
            (r"\bdata\s+loss\b", 3),
            (r"\b(infinite|endless)\s+(loop|recursion)\b", 3),
            (r"\bnull\b", 1),
            (r"\bwrong\b", 2),
            (r"\bincorrect\b", 2),
            (r"\bmissing\b.*\b(check|case|handling)\b", 2),
        ],
    },
    "commit_pr_hygiene": {
        "description": "Commit messages, PR structure, and contribution hygiene",
        "patterns": [
            (r"\bcommit\s+(message|title|description)\b", 3),
            (r"\bsquash\b", 2),
            (r"\brebase\b", 2),
            (r"\bPR\b.*\b(title|description|size|scope)\b", 2),
            (r"\b(changelog|release\s+note)\b", 2),
            (r"\bsign[_\s]?off\b", 2),
            (r"\bCI\b", 1),
            (r"\bformat(ting)?\b", 1),
        ],
    },
    "logging_debugging": {
        "description": "Logging, tracing, and debugging practices",
        "patterns": [
            (r"\blog(ging)?\b", 2),
            (r"\btrac(e|ing)\b", 2),
            (r"\bdebug\b", 1),
            (r"\bprint(ln)?\b", 1),
            (r"\b(warn|info|error|debug)\!\b", 2),
            (r"\b(log level|verbosity)\b", 2),
            (r"\bdbg!\b", 2),
        ],
    },
    "memory_resource_management": {
        "description": "Memory management, resource cleanup, and RAII patterns",
        "patterns": [
            (r"\bmemory\s+(leak|safety|management)\b", 3),
            (r"\bRAII\b", 3),
            (r"\bDrop\b", 2),
            (r"\bresource\b.*\b(leak|cleanup|release|free)\b", 2),
            (r"\b(heap|stack)\s+alloc", 2),
            (r"\blifetime\b", 2),
            (r"\bborrow\s+checker\b", 2),
            (r"\bdangling\b", 3),
            (r"\buse[_\s]after[_\s]free\b", 3),
        ],
    },
}


def classify_comment(body: str) -> dict[str, float]:
    """Return a dict of theme -> score for a comment."""
    scores = {}
    body_lower = body.lower()
    for theme, cfg in THEME_PATTERNS.items():
        score = 0.0
        for pattern, weight in cfg["patterns"]:
            if re.search(pattern, body, re.IGNORECASE):
                score += weight
        if score > 0:
            scores[theme] = score
    return scores


def top_reviewers(comments):
    """Find the most active reviewers."""
    c = Counter(c["reviewer"] for c in comments)
    return c.most_common(20)


def top_reviewed_paths(comments):
    """Find most-reviewed file paths."""
    c = Counter(c["path"] for c in comments if c["path"])
    return c.most_common(30)


def analyze():
    print("Loading dataset...")
    comments, review_level = load_all_comments()
    print(f"Loaded {len(comments)} inline comments, {len(review_level)} review-level comments")

    # Combine inline and review-level for theme analysis
    all_text_items = []
    for c in comments:
        all_text_items.append({
            "body": c["body"],
            "pr": c["pr"],
            "pr_title": c["pr_title"],
            "reviewer": c["reviewer"],
            "path": c.get("path", ""),
            "line": c.get("line"),
            "diff_hunk": c.get("diff_hunk", ""),
            "source": "inline",
        })
    for r in review_level:
        all_text_items.append({
            "body": r["body"],
            "pr": r["pr"],
            "pr_title": r["pr_title"],
            "reviewer": r["reviewer"],
            "path": "",
            "line": None,
            "diff_hunk": "",
            "source": "review",
        })

    print(f"Total text items to analyze: {len(all_text_items)}")

    # Classify each item
    print("Classifying comments by theme...")
    theme_items = defaultdict(list)  # theme -> list of (score, item)

    for item in all_text_items:
        scores = classify_comment(item["body"])
        for theme, score in scores.items():
            theme_items[theme].append((score, item))

    # Sort each theme's items by score descending
    for theme in theme_items:
        theme_items[theme].sort(key=lambda x: -x[0])

    # Build output
    print("Building analysis output...")
    analysis = {
        "metadata": {
            "total_prs": len(glob.glob(os.path.join(DATASET_DIR, "*.json"))),
            "total_inline_comments": len(comments),
            "total_review_comments": len(review_level),
            "top_reviewers": [
                {"reviewer": r, "count": c} for r, c in top_reviewers(comments)
            ],
        },
        "themes": {},
    }

    for theme, cfg in THEME_PATTERNS.items():
        items = theme_items.get(theme, [])
        if not items:
            continue

        # Deduplicate: pick top examples from different PRs
        seen_prs = set()
        examples = []
        for score, item in items:
            if item["pr"] in seen_prs:
                continue
            seen_prs.add(item["pr"])
            # Truncate very long bodies for readability
            body = item["body"]
            if len(body) > 800:
                body = body[:800] + "..."
            ex = {
                "pr": item["pr"],
                "reviewer": item["reviewer"],
                "body": body,
            }
            if item["path"]:
                ex["path"] = item["path"]
            if item["diff_hunk"]:
                hunk = item["diff_hunk"]
                if len(hunk) > 400:
                    hunk = hunk[:400] + "..."
                ex["diff_hunk"] = hunk
            examples.append(ex)
            if len(examples) >= 30:
                break

        analysis["themes"][theme] = {
            "description": cfg["description"],
            "total_matches": len(items),
            "unique_prs": len(seen_prs),
            "top_examples": examples,
        }

    # Sort themes by total_matches descending
    analysis["themes"] = dict(
        sorted(analysis["themes"].items(), key=lambda x: -x[1]["total_matches"])
    )

    # Write output
    with open(OUTPUT_FILE, "w") as f:
        json.dump(analysis, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"\nAnalysis written to {OUTPUT_FILE}")
    print(f"\nTheme summary:")
    for theme, data in analysis["themes"].items():
        print(f"  {theme}: {data['total_matches']} matches across {data['unique_prs']} PRs")


if __name__ == "__main__":
    analyze()

# -*- coding: utf-8 -*-
"""
Validate R2AI results.json and submission.zip format.
"""

import argparse
import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List


REQUIRED_FIELDS = ["id", "question", "answer", "relevant_docs", "relevant_articles"]


def validate_results(results_path: Path, expected_questions_path: Path | None = None) -> int:
    errors: List[str] = []

    if not results_path.exists():
        print(f"[ERROR] results file not found: {results_path}")
        return 1

    with results_path.open("r", encoding="utf-8") as f:
        results = json.load(f)

    if not isinstance(results, list):
        print("[ERROR] results.json must be a JSON array")
        return 1

    expected_ids = None
    if expected_questions_path:
        with expected_questions_path.open("r", encoding="utf-8") as f:
            questions = json.load(f)
        expected_ids = [q["id"] for q in questions]
        if len(results) != len(expected_ids):
            errors.append(f"length mismatch: results={len(results)}, expected={len(expected_ids)}")

    ids = []
    for idx, item in enumerate(results):
        if not isinstance(item, dict):
            errors.append(f"index {idx}: item must be object")
            continue

        for field in REQUIRED_FIELDS:
            if field not in item:
                errors.append(f"index {idx}: missing field {field}")

        if not isinstance(item.get("id"), int):
            errors.append(f"index {idx}: id must be int")

        ids.append(item.get("id"))

        if not isinstance(item.get("question"), str) or not item.get("question", "").strip():
            errors.append(f"index {idx}: question must be non-empty string")

        if not isinstance(item.get("answer"), str) or not item.get("answer", "").strip():
            errors.append(f"index {idx}: answer must be non-empty string")

        if not isinstance(item.get("relevant_docs"), list):
            errors.append(f"index {idx}: relevant_docs must be list")
        else:
            for doc in item["relevant_docs"]:
                if not isinstance(doc, str) or doc.count("|") < 1:
                    errors.append(f"index {idx}: invalid relevant_doc: {doc}")

        if not isinstance(item.get("relevant_articles"), list):
            errors.append(f"index {idx}: relevant_articles must be list")
        else:
            for article in item["relevant_articles"]:
                if not isinstance(article, str) or article.count("|") < 2:
                    errors.append(f"index {idx}: invalid relevant_article: {article}")

    if len(ids) != len(set(ids)):
        errors.append("duplicate ids found")

    if expected_ids is not None:
        missing = sorted(set(expected_ids) - set(ids))
        extra = sorted(set(ids) - set(expected_ids))
        if missing:
            errors.append(f"missing ids: {missing[:20]}{'...' if len(missing) > 20 else ''}")
        if extra:
            errors.append(f"extra ids: {extra[:20]}{'...' if len(extra) > 20 else ''}")

    if errors:
        print("[INVALID]")
        for err in errors[:100]:
            print("-", err)
        if len(errors) > 100:
            print(f"... and {len(errors) - 100} more errors")
        return 1

    print("[VALID] results.json format looks good")
    print(f"Total items: {len(results)}")
    return 0


def validate_zip(zip_path: Path) -> int:
    if not zip_path.exists():
        print(f"[ERROR] zip file not found: {zip_path}")
        return 1

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

    if names != ["results.json"]:
        print("[INVALID ZIP] zip must contain exactly one root-level file named results.json")
        print("Current zip content:")
        for name in names:
            print("-", name)
        return 1

    print("[VALID] submission.zip is flat and contains only results.json")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="results.json")
    parser.add_argument("--questions", default=None)
    parser.add_argument("--zip", default=None)
    args = parser.parse_args()

    status = validate_results(
        results_path=Path(args.results),
        expected_questions_path=Path(args.questions) if args.questions else None,
    )

    if args.zip:
        status = max(status, validate_zip(Path(args.zip)))

    raise SystemExit(status)


if __name__ == "__main__":
    main()

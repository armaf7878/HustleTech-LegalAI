# -*- coding: utf-8 -*-
"""Generate a contest-format results.json and flat submission.zip via the API."""

from __future__ import annotations

import argparse
import json
import time
import zipfile
from pathlib import Path
from typing import Any

import requests


DEFAULT_API_BASE = "http://127.0.0.1:8001"


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).replace("\n", " ").replace("\t", " ").split())


def unique_keep_order(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        normalized = normalize_text(value)
        if normalized and normalized not in seen:
            seen.add(normalized)
            output.append(normalized)
    return output


def call_retrieve(
    *,
    api_base: str,
    question: str,
    search_mode: str,
    top_k: int,
    min_final_k: int,
    max_final_k: int,
    relative_threshold: float,
    absolute_min_score: float,
    rerank_top_n: int,
    rerank_weight: float,
    reranker_model: str,
    use_dynamic_rule: bool,
    timeout: int,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "question": question,
        "search_mode": search_mode,
        "top_k": top_k,
        "min_final_k": min_final_k,
        "max_final_k": max_final_k,
        "relative_threshold": relative_threshold,
        "absolute_min_score": absolute_min_score,
        "rerank_top_n": rerank_top_n,
        "rerank_weight": rerank_weight,
        "use_dynamic_rule": use_dynamic_rule,
    }
    if reranker_model:
        payload["reranker_model"] = reranker_model

    response = requests.post(
        api_base.rstrip("/") + "/api/retrieve",
        json=payload,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def build_answer(retrieved_results: list[dict[str, Any]]) -> str:
    citations: list[str] = []
    headings: list[str] = []

    for result in retrieved_results[:5]:
        article_no = normalize_text(result.get("source_article_no"))
        law_name = normalize_text(result.get("law_name"))
        heading = normalize_text(result.get("heading"))

        if not article_no and result.get("relevant_article"):
            article_no = normalize_text(str(result["relevant_article"]).split("|")[-1])
        if not law_name and result.get("relevant_doc"):
            parts = str(result["relevant_doc"]).split("|")
            if len(parts) >= 2:
                law_name = normalize_text(parts[1])

        if article_no and law_name:
            citations.append(f"{article_no} {law_name}")
        elif article_no:
            citations.append(article_no)
        elif law_name:
            citations.append(law_name)

        if heading:
            headings.append(heading)

    citations = unique_keep_order(citations)
    headings = unique_keep_order(headings)
    if not citations:
        return (
            "Chưa xác định được căn cứ pháp luật đủ rõ từ hệ thống truy xuất. "
            "Cần rà soát thêm văn bản liên quan trước khi áp dụng."
        )

    answer = "Các căn cứ pháp luật liên quan gồm: " + "; ".join(citations) + "."
    if headings:
        answer += " Các căn cứ này điều chỉnh: " + "; ".join(headings) + "."
    return normalize_text(answer)


def build_result_item(
    question_item: dict[str, Any],
    retrieve_response: dict[str, Any],
) -> dict[str, Any]:
    results = [
        result
        for result in retrieve_response.get("results", [])
        if isinstance(result, dict)
    ]
    return {
        "id": question_item["id"],
        "question": question_item["question"],
        "answer": build_answer(results),
        "relevant_docs": unique_keep_order(
            [result.get("relevant_doc") for result in results]
        ),
        "relevant_articles": unique_keep_order(
            [result.get("relevant_article") for result in results]
        ),
    }


def validate_result_item(item: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ["id", "question", "answer", "relevant_docs", "relevant_articles"]
    for key in required:
        if key not in item:
            errors.append(f"missing field: {key}")

    if not isinstance(item.get("id"), int):
        errors.append("id must be int")
    if not isinstance(item.get("question"), str) or not item["question"].strip():
        errors.append("question must be a non-empty string")
    if not isinstance(item.get("answer"), str) or not item["answer"].strip():
        errors.append("answer must be a non-empty string")
    if not isinstance(item.get("relevant_docs"), list):
        errors.append("relevant_docs must be a list")
    if not isinstance(item.get("relevant_articles"), list):
        errors.append("relevant_articles must be a list")

    for value in item.get("relevant_docs", []):
        if not isinstance(value, str) or value.count("|") < 1:
            errors.append(f"invalid relevant_doc format: {value}")
    for value in item.get("relevant_articles", []):
        if not isinstance(value, str) or value.count("|") < 2:
            errors.append(f"invalid relevant_article format: {value}")
    return errors


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def create_zip(results_path: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(results_path, arcname="results.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="R2AIStage1DATA.json")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--output", default="results.json")
    parser.add_argument("--zip", default="submission.zip")

    parser.add_argument("--search-mode", default="dense_rerank")
    parser.add_argument("--top-k", type=int, default=80)
    parser.add_argument("--min-final-k", type=int, default=1)
    parser.add_argument("--max-final-k", type=int, default=5)
    parser.add_argument("--relative-threshold", type=float, default=0.95)
    parser.add_argument("--absolute-min-score", type=float, default=0.45)
    parser.add_argument("--rerank-top-n", type=int, default=10)
    parser.add_argument("--rerank-weight", type=float, default=0.035)
    parser.add_argument("--reranker-model", default="")

    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--sleep", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--use-dynamic-rule", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)
    zip_path = Path(args.zip)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    questions = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(questions, list):
        raise ValueError("Input JSON must be a list of question objects")
    if args.limit > 0:
        questions = questions[: args.limit]

    existing: dict[int, dict[str, Any]] = {}
    if args.resume and output_path.exists():
        for item in json.loads(output_path.read_text(encoding="utf-8")):
            if isinstance(item, dict) and isinstance(item.get("id"), int):
                existing[item["id"]] = item
        print(f"[RESUME] Loaded {len(existing)} existing results")

    total = len(questions)
    for index, question_item in enumerate(questions, start=1):
        question_id = question_item.get("id")
        question = question_item.get("question")
        if not isinstance(question_id, int) or not isinstance(question, str):
            raise ValueError(f"Invalid question item at index {index}")
        if question_id in existing:
            print(f"[{index}/{total}] SKIP id={question_id}")
            continue

        print(f"[{index}/{total}] RETRIEVE id={question_id}")
        response = call_retrieve(
            api_base=args.api_base,
            question=question,
            search_mode=args.search_mode,
            top_k=args.top_k,
            min_final_k=args.min_final_k,
            max_final_k=args.max_final_k,
            relative_threshold=args.relative_threshold,
            absolute_min_score=args.absolute_min_score,
            rerank_top_n=args.rerank_top_n,
            rerank_weight=args.rerank_weight,
            reranker_model=args.reranker_model,
            use_dynamic_rule=args.use_dynamic_rule,
            timeout=args.timeout,
        )
        result_item = build_result_item(question_item, response)
        errors = validate_result_item(result_item)
        if errors:
            raise ValueError(f"Invalid result for id={question_id}: {errors}")

        existing[question_id] = result_item
        ordered_partial = [
            existing[item["id"]]
            for item in questions
            if item.get("id") in existing
        ]
        write_json(output_path, ordered_partial)
        if args.sleep > 0:
            time.sleep(args.sleep)

    final_results = [existing[item["id"]] for item in questions]
    write_json(output_path, final_results)
    create_zip(output_path, zip_path)

    print("DONE")
    print(f"Questions: {total}")
    print(f"Output: {output_path.resolve()}")
    print(f"Zip: {zip_path.resolve()}")


if __name__ == "__main__":
    main()

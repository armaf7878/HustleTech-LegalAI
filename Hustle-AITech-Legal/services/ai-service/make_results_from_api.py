# -*- coding: utf-8 -*-
"""
Generate results.json + submission.zip for R2AI Stage 1.

Flow:
1. Read BTC test questions JSON.
2. Call your local AI service /api/retrieve for each question.
3. Build answer from retrieved legal evidence.
4. Export results.json in required contest format.
5. Create flat submission.zip containing only results.json at root.

Recommended after your retrieval tuning:
top_k=50
min_final_k=1
max_final_k=5
relative_threshold=0.95
absolute_min_score=0.45
"""

import argparse
import json
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests


DEFAULT_API_BASE = "http://127.0.0.1:8001"


def normalize_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return " ".join(str(text).replace("\n", " ").replace("\t", " ").split()).strip()


def trim_text(text: str, max_chars: int = 650) -> str:
    text = normalize_text(text)
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "..."


def unique_keep_order(items: List[Optional[str]]) -> List[str]:
    seen = set()
    output = []
    for item in items:
        item = normalize_text(item)
        if not item:
            continue
        if item not in seen:
            seen.add(item)
            output.append(item)
    return output


def call_retrieve(
    api_base: str,
    question: str,
    search_mode: str,
    top_k: int,
    bm25_top_k: int,
    min_final_k: int,
    max_final_k: int,
    relative_threshold: float,
    absolute_min_score: float,
    dense_weight: float,
    bm25_weight: float,
    rrf_k: int,
    timeout: int,
    use_dynamic_rule: bool,
    
) -> Dict[str, Any]:
    url = api_base.rstrip("/") + "/api/retrieve"

    payload = {
        "question": question,
        "search_mode": search_mode,

        "top_k": top_k,
        "bm25_top_k": bm25_top_k,

        "min_final_k": min_final_k,
        "max_final_k": max_final_k,

        "relative_threshold": relative_threshold,
        "absolute_min_score": absolute_min_score,

        "dense_weight": dense_weight,
        "bm25_weight": bm25_weight,
        "rrf_k": rrf_k,

        "use_dynamic_rule": use_dynamic_rule,
    }

    print("PAYLOAD INFORMATION:", payload)

    response = requests.post(url, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def build_answer_from_retrieval(question: str, retrieved_results: List[Dict[str, Any]]) -> str:
    """
    Current-system answer builder without LLM.
    Purpose:
    - Keep answer grounded in retrieved articles.
    - Mention "Điều X" explicitly for automatic article extraction.
    - Keep it concise enough for dashboard submission.
    """
    valid = []
    for r in retrieved_results:
        article_no = normalize_text(r.get("source_article_no"))
        law_name = normalize_text(r.get("law_name"))
        content = normalize_text(r.get("content_text"))
        heading = normalize_text(r.get("heading"))

        if not article_no and r.get("relevant_article"):
            # relevant_article format: law_id|law_name|Điều X
            parts = str(r["relevant_article"]).split("|")
            if len(parts) >= 3:
                article_no = normalize_text(parts[-1])

        if not law_name and r.get("relevant_doc"):
            parts = str(r["relevant_doc"]).split("|")
            if len(parts) >= 2:
                law_name = normalize_text(parts[1])

        if article_no or law_name or content:
            valid.append({
                "article_no": article_no,
                "law_name": law_name,
                "heading": heading,
                "content": content,
            })

    if not valid:
        return (
            "Chưa tìm thấy căn cứ pháp luật đủ rõ trong hệ thống hiện tại để trả lời chắc chắn. "
            "Cần rà soát thêm văn bản pháp luật liên quan trước khi áp dụng thực tế."
        )

    cited = []
    for item in valid:
        if item["article_no"] and item["law_name"]:
            cited.append(f'{item["article_no"]} {item["law_name"]}')
        elif item["article_no"]:
            cited.append(item["article_no"])
        elif item["law_name"]:
            cited.append(item["law_name"])

    intro = "Căn cứ " + "; ".join(cited[:5]) + ", có thể trả lời như sau:"

    bullets = []
    for idx, item in enumerate(valid[:5], start=1):
        article_no = item["article_no"] or "Điều liên quan"
        law_name = item["law_name"]
        heading = item["heading"]
        content = trim_text(item["content"], max_chars=620)

        prefix_parts = [f"Theo {article_no}"]
        if law_name:
            prefix_parts.append(law_name)
        if heading:
            prefix_parts.append(f"về {heading}")

        prefix = " ".join(prefix_parts)

        if content:
            bullets.append(f"{idx}. {prefix}: {content}")
        else:
            bullets.append(f"{idx}. {prefix}: đây là căn cứ pháp luật liên quan cần được áp dụng để xử lý câu hỏi.")

    conclusion = (
        "Tóm lại, doanh nghiệp nên đối chiếu trực tiếp các căn cứ trên với tình huống thực tế, "
        "hồ sơ nội bộ và nghĩa vụ tuân thủ cụ thể trước khi thực hiện."
    )

    return normalize_text(intro + " " + " ".join(bullets) + " " + conclusion)


def build_result_item(question_item: Dict[str, Any], retrieve_response: Dict[str, Any]) -> Dict[str, Any]:
    results = retrieve_response.get("results", []) or []

    relevant_docs = unique_keep_order([
        r.get("relevant_doc")
        for r in results
        if isinstance(r, dict)
    ])

    relevant_articles = unique_keep_order([
        r.get("relevant_article")
        for r in results
        if isinstance(r, dict)
    ])

    answer = build_answer_from_retrieval(
        question=question_item["question"],
        retrieved_results=results,
    )

    return {
        "id": question_item["id"],
        "question": question_item["question"],
        "answer": answer,
        "relevant_docs": relevant_docs,
        "relevant_articles": relevant_articles,
    }


def validate_result_item(item: Dict[str, Any]) -> List[str]:
    errors = []

    required = ["id", "question", "answer", "relevant_docs", "relevant_articles"]
    for key in required:
        if key not in item:
            errors.append(f"missing field: {key}")

    if not isinstance(item.get("id"), int):
        errors.append("id must be int")

    if not isinstance(item.get("question"), str) or not item.get("question", "").strip():
        errors.append("question must be non-empty string")

    if not isinstance(item.get("answer"), str) or not item.get("answer", "").strip():
        errors.append("answer must be non-empty string")

    if not isinstance(item.get("relevant_docs"), list):
        errors.append("relevant_docs must be list")

    if not isinstance(item.get("relevant_articles"), list):
        errors.append("relevant_articles must be list")

    for doc in item.get("relevant_docs", []):
        if not isinstance(doc, str) or doc.count("|") < 1:
            errors.append(f"invalid relevant_doc format: {doc}")

    for article in item.get("relevant_articles", []):
        if not isinstance(article, str) or article.count("|") < 2:
            errors.append(f"invalid relevant_article format: {article}")

    return errors


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="R2AIStage1DATA.json", help="BTC test questions JSON file")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="FastAPI base URL")
    parser.add_argument("--output", default="results.json", help="Output results JSON")
    parser.add_argument("--zip", default="submission.zip", help="Output flat zip")

    parser.add_argument("--search-mode", default="dense", help="Search mode")
    parser.add_argument("--top-k", type=int, default=50)
    parser.add_argument("--bm25-top-k", type=int, default=20)
    parser.add_argument("--min-final-k", type=int, default=1)
    parser.add_argument("--max-final-k", type=int, default=5)
    parser.add_argument("--relative-threshold", type=float, default=0.95)
    parser.add_argument("--absolute-min-score", type=float, default=0.45)

    parser.add_argument("--dense-weight", type=float, default=0.7)
    parser.add_argument("--bm25-weight", type=float, default=0.3)
    parser.add_argument("--rrf-k", type=int, default=60)

    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--sleep", type=float, default=0.0, help="Sleep seconds between requests")
    parser.add_argument("--limit", type=int, default=0, help="For testing only. 0 = all questions")
    parser.add_argument("--resume", action="store_true", help="Resume from existing output file")
    
    parser.add_argument("--use-dynamic-rule", action="store_true")

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    zip_path = Path(args.zip)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    with input_path.open("r", encoding="utf-8") as f:
        questions = json.load(f)

    if not isinstance(questions, list):
        raise ValueError("Input JSON must be a list of question objects")

    if args.limit and args.limit > 0:
        questions = questions[:args.limit]

    existing_by_id: Dict[int, Dict[str, Any]] = {}
    if args.resume and output_path.exists():
        with output_path.open("r", encoding="utf-8") as f:
            existing = json.load(f)
        for item in existing:
            if isinstance(item, dict) and isinstance(item.get("id"), int):
                existing_by_id[item["id"]] = item
        print(f"[RESUME] Loaded {len(existing_by_id)} existing results")

    final_results: List[Dict[str, Any]] = []
    total = len(questions)

    for idx, q in enumerate(questions, start=1):
        qid = q.get("id")
        question = q.get("question")

        if not isinstance(qid, int) or not isinstance(question, str):
            raise ValueError(f"Invalid question item at index {idx}: {q}")

        if qid in existing_by_id:
            final_results.append(existing_by_id[qid])
            print(f"[{idx}/{total}] SKIP existing id={qid}")
            continue

        print(f"[{idx}/{total}] Retrieving id={qid}...")

        try:
            print("PAYLOAD INFORMATION:", args.relative_threshold)
            retrieve_response = call_retrieve(
                api_base=args.api_base,
                question=question,
                search_mode=args.search_mode,
                top_k=args.top_k,
                bm25_top_k=args.bm25_top_k,
                min_final_k=args.min_final_k,
                max_final_k=args.max_final_k,
                relative_threshold=args.relative_threshold,
                absolute_min_score=args.absolute_min_score,
                dense_weight=args.dense_weight,
                bm25_weight=args.bm25_weight,
                rrf_k=args.rrf_k,
                timeout=args.timeout,
                use_dynamic_rule=args.use_dynamic_rule,
            )

            result_item = build_result_item(q, retrieve_response)

        except Exception as exc:
            print(f"[WARN] Failed id={qid}: {exc}")
            result_item = {
                "id": qid,
                "question": question,
                "answer": (
                    "Hệ thống hiện tại chưa truy hồi được căn cứ pháp luật đủ tin cậy cho câu hỏi này. "
                    "Cần kiểm tra thủ công trước khi áp dụng."
                ),
                "relevant_docs": [],
                "relevant_articles": [],
            }

        errors = validate_result_item(result_item)
        if errors:
            print(f"[WARN] Format errors id={qid}: {errors}")

        final_results.append(result_item)

        # Save after every item for safety/resume.
        write_json(output_path, final_results)

        if args.sleep > 0:
            time.sleep(args.sleep)

    # Ensure output follows the original question order.
    order = {q["id"]: i for i, q in enumerate(questions)}
    final_results.sort(key=lambda item: order.get(item["id"], 10**18))
    write_json(output_path, final_results)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # IMPORTANT: arcname must be exactly results.json at zip root.
        zf.write(output_path, arcname="results.json")

    print("\nDONE")
    print(f"Questions: {total}")
    print(f"Output: {output_path.resolve()}")
    print(f"Zip: {zip_path.resolve()}")
    print("Zip structure must contain only root-level results.json")


if __name__ == "__main__":
    main()

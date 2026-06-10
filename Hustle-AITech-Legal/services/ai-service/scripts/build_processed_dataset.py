import json
import sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.services.dataset_loader import DatasetLoader
from app.services.normalizer import normalize_article


OUTPUT_DIR = ROOT_DIR / "data" / "processed"
OUTPUT_JSONL = OUTPUT_DIR / "legal_articles.jsonl"
OUTPUT_REPORT = OUTPUT_DIR / "build_report.json"

MIN_CONTENT_CHARS = 30


def fill_from_law_cache(normalized, law_cache: dict[str, str]):
    if normalized.law_id and not normalized.law_name:
        cached_name = law_cache.get(normalized.law_id)

        if cached_name:
            normalized.law_name = cached_name
            normalized.relevant_doc = f"{normalized.law_id}|{normalized.law_name}"

            if normalized.source_article_no:
                normalized.relevant_article = (
                    f"{normalized.law_id}|{normalized.law_name}|{normalized.source_article_no}"
                )
                normalized.article_id = normalized.relevant_article

            normalized.parse_warnings = [
                warning
                for warning in normalized.parse_warnings
                if warning != "missing_law_name"
            ]

            if "law_name_filled_from_cache" not in normalized.parse_warnings:
                normalized.parse_warnings.append("law_name_filled_from_cache")

            if normalized.relevant_article:
                normalized.parse_status = "success"

    return normalized


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    loader = DatasetLoader()
    ds = loader.load()

    print(f"[BUILD] Loaded dataset rows: {len(ds)}")
    print("[BUILD] Building law name cache...")

    law_cache = loader.build_law_name_cache(max_rows=None)

    print(f"[BUILD] Law cache size: {len(law_cache)}")
    print(f"[BUILD] Writing output to: {OUTPUT_JSONL}")

    counters = Counter()
    warning_counter = Counter()
    doc_type_counter = Counter()
    topic_counter = Counter()

    duplicate_article_ids = Counter()
    seen_article_ids = set()

    examples_by_status = defaultdict(list)

    with OUTPUT_JSONL.open("w", encoding="utf-8") as f:
        for idx, raw in enumerate(ds):
            counters["raw_total"] += 1

            normalized = normalize_article(dict(raw))

            if not normalized:
                counters["skipped_normalize_none"] += 1
                continue

            normalized = fill_from_law_cache(normalized, law_cache)

            if len(normalized.content_text.strip()) < MIN_CONTENT_CHARS:
                counters["skipped_too_short"] += 1
                continue

            if not normalized.relevant_article:
                counters["missing_relevant_article"] += 1

            if not normalized.relevant_doc:
                counters["missing_relevant_doc"] += 1

            if normalized.article_id in seen_article_ids:
                counters["duplicate_article_id"] += 1
                duplicate_article_ids[normalized.article_id] += 1
            else:
                seen_article_ids.add(normalized.article_id)

            counters[f"parse_status_{normalized.parse_status}"] += 1

            if normalized.doc_type:
                doc_type_counter[normalized.doc_type] += 1
            else:
                doc_type_counter["UNKNOWN"] += 1

            if normalized.topic_title:
                topic_counter[normalized.topic_title] += 1
            else:
                topic_counter["UNKNOWN"] += 1

            for warning in normalized.parse_warnings:
                warning_counter[warning] += 1

            if len(examples_by_status[normalized.parse_status]) < 5:
                examples_by_status[normalized.parse_status].append({
                    "index": idx,
                    "article_id": normalized.article_id,
                    "source_note_text": normalized.source_note_text,
                    "parse_warnings": normalized.parse_warnings,
                })

            f.write(
                json.dumps(
                    normalized.model_dump(),
                    ensure_ascii=False,
                )
                + "\n"
            )

            counters["written_total"] += 1

            if counters["written_total"] % 5000 == 0:
                print(f"[BUILD] Written {counters['written_total']} records...")

    report = {
        "input_rows": len(ds),
        "output_file": str(OUTPUT_JSONL),
        "report_file": str(OUTPUT_REPORT),
        "min_content_chars": MIN_CONTENT_CHARS,
        "counters": dict(counters),
        "parse_status_summary": {
            key.replace("parse_status_", ""): value
            for key, value in counters.items()
            if key.startswith("parse_status_")
        },
        "warning_counter": dict(warning_counter.most_common()),
        "doc_type_counter": dict(doc_type_counter.most_common()),
        "top_topics": dict(topic_counter.most_common(30)),
        "duplicate_article_id_top": dict(duplicate_article_ids.most_common(30)),
        "examples_by_status": dict(examples_by_status),
    }

    with OUTPUT_REPORT.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("[BUILD] Done.")
    print(json.dumps(report["counters"], ensure_ascii=False, indent=2))
    print(f"[BUILD] Report saved to: {OUTPUT_REPORT}")


if __name__ == "__main__":
    main()
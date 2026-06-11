from qdrant_client import QdrantClient
from collections import Counter, defaultdict
import json
from pathlib import Path

QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "legal_articles"

OUTPUT_DIR = Path("../data/embedded_data_total/duplicate_legal_report")
OUTPUT_DIR.mkdir(exist_ok=True)

DUPLICATE_KEYS_JSON = OUTPUT_DIR / "duplicate_keys.json"
DUPLICATE_EXAMPLES_JSONL = OUTPUT_DIR / "duplicate_examples.jsonl"

client = QdrantClient(url=QDRANT_URL)


def normalize(value):
    if value is None:
        return ""
    return str(value).replace("\xa0", " ").strip()


def build_key(payload):
    law_id = normalize(payload.get("law_id")).upper().replace(" ", "")
    source_article_no = normalize(payload.get("source_article_no"))

    if not law_id or not source_article_no:
        return None

    return f"{law_id}|{source_article_no}"


key_counter = Counter()
examples = defaultdict(list)

offset = None
total = 0

while True:
    points, next_offset = client.scroll(
        collection_name=COLLECTION_NAME,
        limit=1000,
        offset=offset,
        with_payload=True,
        with_vectors=False,
    )

    if not points:
        break

    for p in points:
        total += 1
        payload = p.payload or {}

        key = build_key(payload)

        if not key:
            continue

        key_counter[key] += 1

        if len(examples[key]) < 5:
            examples[key].append({
                "point_id": str(p.id),
                "law_id": payload.get("law_id"),
                "law_name": payload.get("law_name"),
                "source_article_no": payload.get("source_article_no"),
                "relevant_article": payload.get("relevant_article"),
                "article_id": payload.get("article_id"),
                "source_url": payload.get("source_url"),
                "content_char_len": payload.get("content_char_len"),
            })

    print("Scanned:", total, "unique_keys:", len(key_counter))

    if next_offset is None:
        break

    offset = next_offset


duplicate_keys = {
    key: count
    for key, count in key_counter.items()
    if count > 1
}

duplicate_keys_sorted = dict(
    sorted(
        duplicate_keys.items(),
        key=lambda x: x[1],
        reverse=True
    )
)

with DUPLICATE_KEYS_JSON.open("w", encoding="utf-8") as f:
    json.dump(duplicate_keys_sorted, f, ensure_ascii=False, indent=2)

with DUPLICATE_EXAMPLES_JSONL.open("w", encoding="utf-8") as f:
    for key, count in duplicate_keys_sorted.items():
        f.write(json.dumps({
            "dedup_key": key,
            "count": count,
            "examples": examples[key],
        }, ensure_ascii=False) + "\n")

print("DONE")
print("Total points scanned:", total)
print("Unique keys:", len(key_counter))
print("Duplicate key count:", len(duplicate_keys_sorted))
print("Duplicate records extra:", sum(c - 1 for c in duplicate_keys_sorted.values()))
print("Output duplicate keys:", DUPLICATE_KEYS_JSON)
print("Output examples:", DUPLICATE_EXAMPLES_JSONL)
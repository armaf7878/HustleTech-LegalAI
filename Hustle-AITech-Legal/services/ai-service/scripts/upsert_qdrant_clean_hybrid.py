import gzip
import json
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PayloadSchemaType,
)
from tqdm import tqdm


# =========================
# CONFIG
# =========================

QDRANT_URL = "http://localhost:6333"

# Collection mới, không ảnh hưởng collection cũ legal_articles
# COLLECTION_NAME = "Dataset_Hybrid_Clean_Dedup"
COLLECTION_NAME = "Dataset_Hybrid_Embbeding_Model_Trained_V1"

VECTOR_SIZE = 1024
UPSERT_BATCH_SIZE = 128
RECREATE_COLLECTION = True

# Chỉ dùng 1 folder embedding tổng đã merge
EMBEDDINGS_DIR = Path("../data/Dataset_Hybrid_Clean_Dedup/embedding_dataset_hybrid_after_trained_model")


print("QDRANT_URL:", QDRANT_URL)
print("COLLECTION_NAME:", COLLECTION_NAME)
print("EMBEDDINGS_DIR:", EMBEDDINGS_DIR.resolve())
print("EXISTS:", EMBEDDINGS_DIR.exists())


# =========================
# HELPERS
# =========================

def find_embedding_files(embeddings_dir: Path) -> List[Path]:
    if not embeddings_dir.exists():
        raise FileNotFoundError(f"Embedding dir not found: {embeddings_dir.resolve()}")

    files = sorted([
        f for f in embeddings_dir.rglob("*.gz")
        if f.is_file()
        and "embeddings_" in f.name
        and f.name.endswith(".gz")
    ])

    if not files:
        raise FileNotFoundError(
            f"Không tìm thấy embeddings_*.jsonl.gz trong: {embeddings_dir.resolve()}"
        )

    print("[FOUND EMBEDDING FILES]", len(files))

    for f in files[:20]:
        print(" -", f)

    return files


def normalize_point_id(value: Any) -> Any:
    if value is None:
        return None

    if isinstance(value, int):
        return value

    value = str(value).strip()

    if not value:
        return None

    if value.isdigit():
        return int(value)

    try:
        uuid.UUID(value)
        return value
    except Exception:
        pass

    # Qdrant không nhận string thường làm id.
    # Chuyển string bất kỳ thành UUID ổn định.
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, value))


def build_fallback_point_id(row: Dict[str, Any]) -> str:
    payload = row.get("payload") or {}

    key = (
        payload.get("relevant_article")
        or payload.get("article_id")
        or json.dumps(payload, ensure_ascii=False, sort_keys=True)[:500]
    )

    return str(uuid.uuid5(uuid.NAMESPACE_DNS, key))


def iter_embedding_rows(files: List[Path]) -> Iterable[Dict[str, Any]]:
    for file_path in files:
        print(f"[READ] {file_path}")

        with gzip.open(file_path, "rt", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()

                if not line:
                    continue

                try:
                    row = json.loads(line)
                    row["_source_file"] = str(file_path)
                    row["_line_no"] = line_no
                    yield row
                except json.JSONDecodeError:
                    print(f"[WARN] Invalid JSON: {file_path}:{line_no}")
                    continue


def create_payload_indexes(client: QdrantClient, collection_name: str):
    indexed_fields = [
        "law_id",
        "doc_type",
        "topic_title",
        "subject_title",
        "relevant_doc",
        "relevant_article",
        "source_article_no",
    ]

    for field in indexed_fields:
        try:
            client.create_payload_index(
                collection_name=collection_name,
                field_name=field,
                field_schema=PayloadSchemaType.KEYWORD,
            )
            print("[INDEX CREATED]", field)
        except Exception as e:
            print("[INDEX SKIP]", field, "-", repr(e))


# =========================
# MAIN
# =========================

def main():
    files = find_embedding_files(EMBEDDINGS_DIR)

    client = QdrantClient(url=QDRANT_URL)

    if RECREATE_COLLECTION:
        print(f"[QDRANT] Recreate collection: {COLLECTION_NAME}")

        client.recreate_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )
    else:
        if not client.collection_exists(COLLECTION_NAME):
            print(f"[QDRANT] Create collection: {COLLECTION_NAME}")

            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=VECTOR_SIZE,
                    distance=Distance.COSINE,
                ),
            )
        else:
            print(f"[QDRANT] Use existing collection: {COLLECTION_NAME}")

    create_payload_indexes(client, COLLECTION_NAME)

    batch: List[PointStruct] = []

    total_read = 0
    total_upserted = 0
    skipped = 0
    bad_vector = 0
    bad_payload = 0
    missing_source = 0
    duplicate_point_ids = 0

    seen_point_ids = set()

    for row in tqdm(iter_embedding_rows(files), desc="Upserting merged clean embeddings"):
        total_read += 1

        vector = row.get("vector")
        payload = row.get("payload")

        if not isinstance(vector, list) or len(vector) != VECTOR_SIZE:
            bad_vector += 1
            skipped += 1
            continue

        if not isinstance(payload, dict):
            bad_payload += 1
            skipped += 1
            continue

        if not payload.get("relevant_article") or not payload.get("relevant_doc"):
            missing_source += 1
            skipped += 1
            continue

        point_id = normalize_point_id(row.get("point_id"))

        if point_id is None:
            point_id = build_fallback_point_id(row)

        if point_id in seen_point_ids:
            duplicate_point_ids += 1

        seen_point_ids.add(point_id)

        batch.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload=payload,
            )
        )

        if len(batch) >= UPSERT_BATCH_SIZE:
            client.upsert(
                collection_name=COLLECTION_NAME,
                points=batch,
                wait=True,
            )
            total_upserted += len(batch)
            batch = []

    if batch:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=batch,
            wait=True,
        )
        total_upserted += len(batch)

    count = client.count(
        collection_name=COLLECTION_NAME,
        exact=True,
    ).count

    print("\n[DONE] Upsert completed.")
    print("[DONE] Collection:", COLLECTION_NAME)
    print("[DONE] Total read:", total_read)
    print("[DONE] Total upserted:", total_upserted)
    print("[DONE] Qdrant count:", count)
    print("[DONE] Skipped:", skipped)
    print("[DONE] Bad vector:", bad_vector)
    print("[DONE] Bad payload:", bad_payload)
    print("[DONE] Missing relevant source:", missing_source)
    print("[DONE] Duplicate point ids seen:", duplicate_point_ids)


if __name__ == "__main__":
    main()
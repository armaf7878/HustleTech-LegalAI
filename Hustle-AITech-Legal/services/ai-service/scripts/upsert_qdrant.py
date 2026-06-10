import gzip
import json
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from tqdm import tqdm


QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "legal_articles"
VECTOR_SIZE = 1024
EMBEDDINGS_DIR = Path("../data/embedded_data_total/")
UPSERT_BATCH_SIZE = 64
RECREATE_COLLECTION = True


print("Dir:", EMBEDDINGS_DIR)
print("Exists:", EMBEDDINGS_DIR.exists())

def iter_embedding_rows(embeddings_dir: Path):
    files = sorted([
        f for f in EMBEDDINGS_DIR.iterdir()
        if f.is_file()
        and "embeddings_" in f.name
        and f.name.endswith(".gz")
    ])

    if not files:
        raise FileNotFoundError(f"Không tìm thấy embeddings_*.jsonl.gz trong: {embeddings_dir}")

    for file_path in files:
        print(f"[READ] {file_path}")
        with gzip.open(file_path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)


def main():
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

    batch = []
    total = 0

    for row in tqdm(iter_embedding_rows(EMBEDDINGS_DIR), desc="Upserting"):
        batch.append(
            PointStruct(
                id=row["point_id"],
                vector=row["vector"],
                payload=row["payload"],
            )
        )

        if len(batch) >= UPSERT_BATCH_SIZE:
            client.upsert(collection_name=COLLECTION_NAME, points=batch)
            total += len(batch)
            batch = []

    if batch:
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        total += len(batch)

    count = client.count(collection_name=COLLECTION_NAME, exact=True).count

    print("[DONE] Upsert completed.")
    print(f"[DONE] Total upserted: {total}")
    print(f"[DONE] Qdrant count: {count}")


if __name__ == "__main__":
    main()

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/processed", tags=["Processed Dataset"])

ROOT_DIR = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORT_PATH = PROCESSED_DIR / "build_report.json"
JSONL_PATH = PROCESSED_DIR / "legal_articles.jsonl"


@router.get("/report")
def get_build_report():
    if not REPORT_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="build_report.json not found. Run scripts/build_processed_dataset.py first.",
        )

    with REPORT_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/sample")
def get_processed_sample(limit: int = Query(default=5, ge=1, le=20)):
    if not JSONL_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="legal_articles.jsonl not found. Run scripts/build_processed_dataset.py first.",
        )

    items = []

    with JSONL_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            if len(items) >= limit:
                break

            line = line.strip()
            if not line:
                continue

            items.append(json.loads(line))

    return {
        "limit": limit,
        "items": items,
    }
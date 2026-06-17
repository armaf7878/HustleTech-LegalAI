import os
from pathlib import Path

from dotenv import load_dotenv

AI_SERVICE_ROOT = Path(__file__).resolve().parents[2]
APP_CODEX_ROOT = AI_SERVICE_ROOT / "app-codex"
DEFAULT_RERANKER_PATH = APP_CODEX_ROOT / "models" / "mmarco_zalo_hardneg_reranker_v1"

load_dotenv(AI_SERVICE_ROOT / ".env")


def resolve_model_name(value: str) -> str:
    path = Path(value)
    if path.is_absolute():
        return str(path)
    local_path = AI_SERVICE_ROOT / path
    return str(local_path) if local_path.exists() else value


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Legal AI Service")
    APP_ENV: str = os.getenv("APP_ENV", "development")

    HF_DATASET_NAME: str = os.getenv("HF_DATASET_NAME", "tmquan/phapdien-moj-gov-vn")
    HF_DATASET_CONFIG: str = os.getenv("HF_DATASET_CONFIG", "articles")
    HF_DATASET_SPLIT: str = os.getenv("HF_DATASET_SPLIT", "train")

    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "Dataset_Hybrid_Embbeding_Model_Trained_V1")
    QDRANT_TIMEOUT: int = int(os.getenv("QDRANT_TIMEOUT", "120"))

    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
    EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))

    INDEX_ONLY_VALID_ARTICLES: bool = (
        os.getenv("INDEX_ONLY_VALID_ARTICLES", "true").lower() == "true"
    )

    RETRIEVAL_SEARCH_MODE: str = os.getenv("RETRIEVAL_SEARCH_MODE", "dense_rerank")
    RETRIEVAL_TOP_K: int = int(os.getenv("RETRIEVAL_TOP_K", "80"))
    RETRIEVAL_MIN_FINAL_K: int = int(os.getenv("RETRIEVAL_MIN_FINAL_K", "1"))
    RETRIEVAL_MAX_FINAL_K: int = int(os.getenv("RETRIEVAL_MAX_FINAL_K", "5"))
    RETRIEVAL_RELATIVE_THRESHOLD: float = float(
        os.getenv("RETRIEVAL_RELATIVE_THRESHOLD", "0.95")
    )
    RETRIEVAL_ABSOLUTE_MIN_SCORE: float = float(
        os.getenv("RETRIEVAL_ABSOLUTE_MIN_SCORE", "0.45")
    )

    RERANKER_MODEL: str = resolve_model_name(
        os.getenv(
            "RERANKER_MODEL",
            str(DEFAULT_RERANKER_PATH)
            if DEFAULT_RERANKER_PATH.exists()
            else "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        )
    )
    RERANK_TOP_N: int = int(os.getenv("RERANK_TOP_N", "10"))
    RERANK_WEIGHT: float = float(os.getenv("RERANK_WEIGHT", "0.035"))
    RERANK_MAX_CHARS: int = int(os.getenv("RERANK_MAX_CHARS", "1600"))
    RERANK_BATCH_SIZE: int = int(os.getenv("RERANK_BATCH_SIZE", "8"))
    TORCH_THREADS: int = int(os.getenv("TORCH_THREADS", "2"))

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

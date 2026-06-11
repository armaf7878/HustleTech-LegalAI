import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Legal AI Service")
    APP_ENV: str = os.getenv("APP_ENV", "development")

    HF_DATASET_NAME: str = os.getenv("HF_DATASET_NAME", "tmquan/phapdien-moj-gov-vn")
    HF_DATASET_CONFIG: str = os.getenv("HF_DATASET_CONFIG", "articles")
    HF_DATASET_SPLIT: str = os.getenv("HF_DATASET_SPLIT", "train")

    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "Dataset_Hybrid_Clean_Dedup")

    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
    EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))

    INDEX_ONLY_VALID_ARTICLES: bool = (
        os.getenv("INDEX_ONLY_VALID_ARTICLES", "true").lower() == "true"
    )
    
    # BM25 / Hybrid search
    LEGAL_ARTICLES_JSONL: str = "data/processed/legal_articles.jsonl"

    BM25_TOP_K: int = 50
    HYBRID_DENSE_WEIGHT: float = 0.6
    HYBRID_BM25_WEIGHT: float = 0.4
    HYBRID_RRF_K: int = 60

    LEGAL_ARTICLES_FTS_DB: str = "data/Dataset_Hybrid_Clean_Dedup/index/legal_articles_fts.db"

    class Config:
        env_file = ".env"
        extra = "ignore"
settings = Settings()
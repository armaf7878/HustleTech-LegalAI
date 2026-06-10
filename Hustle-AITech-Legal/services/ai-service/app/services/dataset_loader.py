from datasets import load_dataset
from app.core.config import settings


class DatasetLoader:
    def __init__(self):
        self.dataset_name = settings.HF_DATASET_NAME
        self.dataset_config = settings.HF_DATASET_CONFIG
        self.dataset_split = settings.HF_DATASET_SPLIT
        self._dataset = None

    def load(self):
        if self._dataset is None:
            self._dataset = load_dataset(
                self.dataset_name,
                self.dataset_config,
                split=self.dataset_split,
            )
        return self._dataset

    def get_info(self) -> dict:
        print(5*"="+"ĐANG LOAD DATASET ..."+5*"=")
        ds = self.load()

        return {
            "dataset_name": self.dataset_name,
            "dataset_config": self.dataset_config,
            "dataset_split": self.dataset_split,
            "num_rows": len(ds),
            "columns": list(ds.column_names),
        }

    def get_sample(self, limit: int = 5) -> list[dict]:
        ds = self.load()
        limit = max(1, min(limit, 20))

        samples = []
        for item in ds.select(range(limit)):
            samples.append(dict(item))

        return samples
    
    def build_law_name_cache(self, max_rows: int | None = None) -> dict:
        from app.services.source_parser import parse_source_note

        ds = self.load()
        cache: dict[str, str] = {}

        total = len(ds) if max_rows is None else min(max_rows, len(ds))

        for item in ds.select(range(total)):
            parsed = parse_source_note(item.get("source_note_text"))

            if parsed.law_id and parsed.law_name:
                if parsed.law_id not in cache:
                    cache[parsed.law_id] = parsed.law_name

        return cache
    
    def get_normalized_sample(self, limit: int = 5) -> list[dict]:
        from app.services.normalizer import normalize_article

        ds = self.load()
        limit = max(1, min(limit, 20))

        law_cache = self.build_law_name_cache(max_rows=5000)

        samples = []
        for item in ds.select(range(limit)):
            normalized = normalize_article(dict(item))
            if not normalized:
                continue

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
                    normalized.parse_warnings.append("law_name_filled_from_cache")

                    if normalized.relevant_article:
                        normalized.parse_status = "success"

            samples.append(normalized.model_dump())

        return samples
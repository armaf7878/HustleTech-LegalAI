# from fastapi import APIRouter, Query
# from app.services.dataset_loader import DatasetLoader
# from app.services.normalizer import normalize_article

# router = APIRouter(prefix="/api/dataset", tags=["Dataset"])

# loader = DatasetLoader()


# @router.get("/info")
# def get_dataset_info():
#     return loader.get_info()


# @router.get("/sample")
# def get_dataset_sample(limit: int = Query(default=5, ge=1, le=20)):
#     items = loader.get_normalized_sample(limit=limit)

#     return {
#         "limit": limit,
#         "normalized_count": len(items),
#         "items": items,
#     }

# @router.get("/law-cache")
# def get_law_cache_preview(limit: int = Query(default=20, ge=1, le=100)):
#     cache = loader.build_law_name_cache(max_rows=5000)

#     items = []
#     for law_id, law_name in list(cache.items())[:limit]:
#         items.append({
#             "law_id": law_id,
#             "law_name": law_name,
#         })

#     return {
#         "total_cached": len(cache),
#         "items": items,
#     }
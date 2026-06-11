from fastapi import FastAPI
from app.core.config import settings
from app.api.routes.health_routes import router as health_router
# from app.api.routes.dataset_routes import router as dataset_router
from app.api.routes.processed_routes import router as processed_router
from app.api.routes.search_routes import router as search_router
from app.api.routes.retrieval_routes import router as retrieval_router
from app.api.routes.answer_routes import router as answer_router
from app.api.routes.evaluation_routes import router as evaluation_router

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
)

app.include_router(health_router)
# app.include_router(dataset_router)
app.include_router(processed_router)
app.include_router(search_router)
app.include_router(retrieval_router)
app.include_router(answer_router)
app.include_router(evaluation_router)

@app.get("/")
def root():
    return {
        "message": "Hustle AITech Legal AI Service is running",
        "docs": "/docs",
    }
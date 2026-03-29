from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.session import init_db
from app.api.routes_models import router as models_router
from app.api.routes_tests import router as tests_router
from app.api.routes_prompts import router as prompts_router
from app.api.routes_compare import router as compare_router
from app.api.routes_recommend import router as recommend_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="LLM Bias Detector",
    description="Detect, compare, and mitigate biases across LLMs",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(models_router, prefix="/api/models", tags=["models"])
app.include_router(tests_router, prefix="/api/tests", tags=["tests"])
app.include_router(prompts_router, prefix="/api/prompts", tags=["prompts"])
app.include_router(compare_router, prefix="/api/compare", tags=["compare"])
app.include_router(recommend_router, prefix="/api/recommend", tags=["recommend"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}

"""API routes for model recommendations."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.recommender.engine import recommend_models, get_available_tasks

router = APIRouter()


@router.get("")
async def get_recommendations(
    task: str = Query("general", description="Task type: hiring, admissions, performance_review, content_generation, general"),
    categories: str | None = Query(None, description="Comma-separated bias categories to consider"),
    max_bias: float = Query(0.5, description="Maximum acceptable average bias score (0-1)"),
    db: AsyncSession = Depends(get_db),
):
    cat_list = [c.strip() for c in categories.split(",")] if categories else None
    return await recommend_models(db, task=task, categories=cat_list, max_bias_threshold=max_bias)


@router.get("/tasks")
async def list_tasks():
    return get_available_tasks()

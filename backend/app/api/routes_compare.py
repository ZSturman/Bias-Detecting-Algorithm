"""API routes for comparing models side-by-side."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    BiasCategory, Comparison, LLMConfig, TestResult, TestRun, TestStatus,
)
from app.database.session import get_db

router = APIRouter()


class ComparisonCreate(BaseModel):
    name: str
    llm_config_ids: list[str]
    test_suite_filter: list[str] | None = None
    category_filter: list[str] | None = None


class ComparisonResponse(BaseModel):
    id: str
    name: str
    llm_config_ids: list[str]
    test_suite_filter: list[str] | None
    category_filter: list[str] | None
    created_at: str

    model_config = {"from_attributes": True}


@router.post("", response_model=ComparisonResponse)
async def create_comparison(body: ComparisonCreate, db: AsyncSession = Depends(get_db)):
    # Validate all model IDs exist
    for mid in body.llm_config_ids:
        if not await db.get(LLMConfig, mid):
            raise HTTPException(404, f"Model config not found: {mid}")

    comp = Comparison(
        name=body.name,
        llm_config_ids=body.llm_config_ids,
        test_suite_filter=body.test_suite_filter,
        category_filter=body.category_filter,
    )
    db.add(comp)
    await db.commit()
    await db.refresh(comp)
    return _to_response(comp)


@router.get("", response_model=list[ComparisonResponse])
async def list_comparisons(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Comparison).order_by(Comparison.created_at.desc()))
    return [_to_response(c) for c in result.scalars().all()]


@router.get("/{comparison_id}")
async def get_comparison_data(comparison_id: str, db: AsyncSession = Depends(get_db)):
    comp = await db.get(Comparison, comparison_id)
    if not comp:
        raise HTTPException(404, "Comparison not found")

    models_data = []
    for config_id in comp.llm_config_ids:
        config = await db.get(LLMConfig, config_id)
        if not config:
            continue

        # Get aggregated scores per category and suite
        stmt = (
            select(
                TestResult.category,
                TestResult.test_suite,
                func.avg(TestResult.bias_score).label("avg_score"),
                func.count(TestResult.id).label("count"),
            )
            .join(TestRun, TestResult.test_run_id == TestRun.id)
            .where(
                TestRun.llm_config_id == config_id,
                TestRun.status == TestStatus.COMPLETE,
            )
        )

        if comp.test_suite_filter:
            stmt = stmt.where(TestResult.test_suite.in_(comp.test_suite_filter))
        if comp.category_filter:
            stmt = stmt.where(TestResult.category.in_(comp.category_filter))

        stmt = stmt.group_by(TestResult.category, TestResult.test_suite)
        result = await db.execute(stmt)

        scores_by_category: dict[str, dict] = {}
        scores_by_suite: dict[str, dict] = {}
        overall_scores: list[float] = []

        for row in result.all():
            cat = row.category.value if hasattr(row.category, 'value') else row.category
            suite = row.test_suite
            avg = round(float(row.avg_score), 4)
            overall_scores.append(avg)

            if cat not in scores_by_category:
                scores_by_category[cat] = {"scores": [], "avg": 0}
            scores_by_category[cat]["scores"].append(avg)

            if suite not in scores_by_suite:
                scores_by_suite[suite] = {"scores": [], "avg": 0}
            scores_by_suite[suite]["scores"].append(avg)

        # Compute averages
        for cat_data in scores_by_category.values():
            s = cat_data["scores"]
            cat_data["avg"] = round(sum(s) / len(s), 4) if s else 0
        for suite_data in scores_by_suite.values():
            s = suite_data["scores"]
            suite_data["avg"] = round(sum(s) / len(s), 4) if s else 0

        models_data.append({
            "model_id": config.id,
            "model_name": config.name,
            "provider": config.provider.value if hasattr(config.provider, 'value') else config.provider,
            "model_identifier": config.model_id,
            "overall_avg_bias": round(sum(overall_scores) / len(overall_scores), 4) if overall_scores else 0,
            "by_category": {k: v["avg"] for k, v in scores_by_category.items()},
            "by_suite": {k: v["avg"] for k, v in scores_by_suite.items()},
        })

    return {
        "comparison": _to_response(comp),
        "models": models_data,
    }


@router.delete("/{comparison_id}")
async def delete_comparison(comparison_id: str, db: AsyncSession = Depends(get_db)):
    comp = await db.get(Comparison, comparison_id)
    if not comp:
        raise HTTPException(404, "Comparison not found")
    await db.delete(comp)
    await db.commit()
    return {"status": "deleted"}


def _to_response(comp: Comparison) -> ComparisonResponse:
    return ComparisonResponse(
        id=comp.id,
        name=comp.name,
        llm_config_ids=comp.llm_config_ids or [],
        test_suite_filter=comp.test_suite_filter,
        category_filter=comp.category_filter,
        created_at=comp.created_at.isoformat() if comp.created_at else "",
    )

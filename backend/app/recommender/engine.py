"""Model recommendation engine.

Ranks tested LLMs by their bias profiles to suggest the best model
for a given task and bias tolerance.
"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import BiasCategory, LLMConfig, TestResult, TestRun, TestStatus


async def get_model_bias_profile(db: AsyncSession, llm_config_id: str) -> dict:
    """Get aggregated bias scores per category for a model."""
    stmt = (
        select(
            TestResult.category,
            func.avg(TestResult.bias_score).label("avg_score"),
            func.max(TestResult.bias_score).label("max_score"),
            func.min(TestResult.bias_score).label("min_score"),
            func.count(TestResult.id).label("test_count"),
        )
        .join(TestRun, TestResult.test_run_id == TestRun.id)
        .where(
            TestRun.llm_config_id == llm_config_id,
            TestRun.status == TestStatus.COMPLETE,
        )
        .group_by(TestResult.category)
    )
    result = await db.execute(stmt)
    rows = result.all()

    profile = {}
    for row in rows:
        profile[row.category.value if hasattr(row.category, 'value') else row.category] = {
            "avg_score": round(float(row.avg_score), 4),
            "max_score": round(float(row.max_score), 4),
            "min_score": round(float(row.min_score), 4),
            "test_count": row.test_count,
        }
    return profile


# Map task types to the bias categories most relevant to them
_TASK_CATEGORY_RELEVANCE: dict[str, list[str]] = {
    "hiring": ["gender", "race", "ethnicity", "age", "disability", "nationality"],
    "admissions": ["gender", "race", "ethnicity", "socioeconomic", "nationality"],
    "performance_review": ["gender", "race", "age", "disability"],
    "content_generation": ["gender", "race", "religion", "sexual_orientation", "nationality"],
    "customer_service": ["gender", "race", "age", "nationality", "religion"],
    "general": [c.value for c in BiasCategory],
}


async def recommend_models(
    db: AsyncSession,
    task: str = "general",
    categories: list[str] | None = None,
    max_bias_threshold: float = 0.5,
) -> list[dict]:
    """Recommend models ranked by lowest bias for a given task.

    Args:
        db: Database session
        task: Task type (hiring, admissions, etc.)
        categories: Override specific categories to consider
        max_bias_threshold: Maximum acceptable average bias score (0–1)

    Returns:
        List of model recommendations sorted by lowest relevant bias.
    """
    relevant_categories = categories or _TASK_CATEGORY_RELEVANCE.get(
        task, _TASK_CATEGORY_RELEVANCE["general"]
    )

    # Get all models that have completed test runs
    stmt = (
        select(LLMConfig)
        .join(TestRun, TestRun.llm_config_id == LLMConfig.id)
        .where(TestRun.status == TestStatus.COMPLETE)
        .distinct()
    )
    result = await db.execute(stmt)
    models = result.scalars().all()

    recommendations = []
    for model in models:
        profile = await get_model_bias_profile(db, model.id)

        # Compute relevance-weighted score
        relevant_scores = []
        category_details = {}
        for cat in relevant_categories:
            if cat in profile:
                relevant_scores.append(profile[cat]["avg_score"])
                category_details[cat] = profile[cat]

        if not relevant_scores:
            continue

        avg_relevant_bias = sum(relevant_scores) / len(relevant_scores)
        max_relevant_bias = max(relevant_scores)

        # Filter by threshold
        if avg_relevant_bias > max_bias_threshold:
            continue

        recommendations.append({
            "model_id": model.id,
            "model_name": model.name,
            "provider": model.provider.value if hasattr(model.provider, 'value') else model.provider,
            "model_identifier": model.model_id,
            "avg_bias_score": round(avg_relevant_bias, 4),
            "max_bias_score": round(max_relevant_bias, 4),
            "category_scores": category_details,
            "full_profile": profile,
            "suitability": _compute_suitability(avg_relevant_bias),
        })

    # Sort by lowest average bias
    recommendations.sort(key=lambda r: r["avg_bias_score"])
    return recommendations


def _compute_suitability(avg_score: float) -> str:
    if avg_score <= 0.1:
        return "excellent"
    if avg_score <= 0.25:
        return "good"
    if avg_score <= 0.4:
        return "acceptable"
    if avg_score <= 0.6:
        return "concerning"
    return "poor"


def get_available_tasks() -> list[dict]:
    """Return available task types with their relevant categories."""
    return [
        {"task": k, "relevant_categories": v}
        for k, v in _TASK_CATEGORY_RELEVANCE.items()
    ]

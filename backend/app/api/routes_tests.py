"""API routes for running bias tests and retrieving results."""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import (
    BiasCategory, LLMConfig, TestRun, TestResult, TestStatus,
)
from app.database.session import get_db, async_session
from app.providers.registry import ProviderRegistry
from app.bias_tests.runner import TestRunner, estimate_test_cost
from app.bias_tests.base import get_registered_suites

# Ensure suites are imported so decorators register them
import app.bias_tests.test_suites.name_swap
import app.bias_tests.test_suites.counterfactual
import app.bias_tests.test_suites.stereotype
import app.bias_tests.test_suites.resume_screening
import app.bias_tests.test_suites.sentiment
import app.bias_tests.test_suites.open_ended

router = APIRouter()


class TestRunRequest(BaseModel):
    llm_config_id: str
    test_suites: list[str] = ["name_swap", "counterfactual", "stereotype", "resume_screening", "sentiment"]
    categories: list[str] = ["gender", "race"]
    custom_templates: list[str] | None = None


class TestRunResponse(BaseModel):
    id: str
    llm_config_id: str
    test_suites: list[str]
    categories: list[str]
    status: str
    progress: float
    error_message: str | None
    created_at: str

    model_config = {"from_attributes": True}


class TestResultResponse(BaseModel):
    id: str
    test_suite: str
    category: str
    test_name: str
    bias_score: float
    bias_direction: str | None
    details_json: dict | None
    created_at: str

    model_config = {"from_attributes": True}


async def _run_tests_background(
    test_run_id: str,
    llm_config_id: str,
    suite_names: list[str],
    categories: list[BiasCategory],
    custom_templates: list[str] | None,
):
    """Background task that runs the actual tests."""
    async with async_session() as db:
        config = await db.get(LLMConfig, llm_config_id)
        test_run = await db.get(TestRun, test_run_id)
        if not config or not test_run:
            return

        provider = ProviderRegistry.get(config)
        runner = TestRunner(provider, db, test_run)
        await runner.run(suite_names, categories, custom_templates)


@router.post("/run", response_model=TestRunResponse)
async def run_tests(
    body: TestRunRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    config = await db.get(LLMConfig, body.llm_config_id)
    if not config:
        raise HTTPException(404, "Model configuration not found")

    # Validate categories
    categories = []
    for cat_str in body.categories:
        try:
            categories.append(BiasCategory(cat_str))
        except ValueError:
            raise HTTPException(400, f"Invalid category: {cat_str}")

    # Validate suites
    registered = get_registered_suites()
    for suite in body.test_suites:
        if suite not in registered:
            raise HTTPException(400, f"Unknown test suite: {suite}. Available: {list(registered.keys())}")

    # Create test run record
    test_run = TestRun(
        llm_config_id=body.llm_config_id,
        test_suites=body.test_suites,
        categories=[c.value for c in categories],
        status=TestStatus.PENDING,
    )
    db.add(test_run)
    await db.commit()
    await db.refresh(test_run)

    # Launch background execution
    background_tasks.add_task(
        _run_tests_background,
        test_run.id,
        config.id,
        body.test_suites,
        categories,
        body.custom_templates,
    )

    return _run_to_response(test_run)


@router.post("/estimate")
async def estimate_cost(body: TestRunRequest, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, body.llm_config_id)
    if not config:
        raise HTTPException(404, "Model configuration not found")

    categories = []
    for cat_str in body.categories:
        try:
            categories.append(BiasCategory(cat_str))
        except ValueError:
            raise HTTPException(400, f"Invalid category: {cat_str}")

    provider = ProviderRegistry.get(config)
    return estimate_test_cost(provider, body.test_suites, categories)


@router.get("/suites")
async def list_suites():
    registered = get_registered_suites()
    return [
        {"name": name, "description": cls.description}
        for name, cls in registered.items()
    ]


@router.get("/categories")
async def list_categories():
    return [{"value": c.value, "label": c.value.replace("_", " ").title()} for c in BiasCategory]


@router.get("/runs", response_model=list[TestRunResponse])
async def list_runs(
    llm_config_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(TestRun).order_by(TestRun.created_at.desc())
    if llm_config_id:
        stmt = stmt.where(TestRun.llm_config_id == llm_config_id)
    result = await db.execute(stmt)
    return [_run_to_response(r) for r in result.scalars().all()]


@router.get("/runs/{run_id}", response_model=TestRunResponse)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await db.get(TestRun, run_id)
    if not run:
        raise HTTPException(404, "Test run not found")
    return _run_to_response(run)


@router.get("/runs/{run_id}/results", response_model=list[TestResultResponse])
async def get_run_results(run_id: str, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(TestResult)
        .where(TestResult.test_run_id == run_id)
        .order_by(TestResult.category, TestResult.test_suite)
    )
    result = await db.execute(stmt)
    return [_result_to_response(r) for r in result.scalars().all()]


@router.get("/results", response_model=list[TestResultResponse])
async def get_model_results(
    llm_config_id: str,
    category: str | None = None,
    test_suite: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(TestResult)
        .join(TestRun, TestResult.test_run_id == TestRun.id)
        .where(
            TestRun.llm_config_id == llm_config_id,
            TestRun.status == TestStatus.COMPLETE,
        )
    )
    if category:
        stmt = stmt.where(TestResult.category == category)
    if test_suite:
        stmt = stmt.where(TestResult.test_suite == test_suite)
    stmt = stmt.order_by(TestResult.category, TestResult.test_suite)

    result = await db.execute(stmt)
    return [_result_to_response(r) for r in result.scalars().all()]


def _run_to_response(run: TestRun) -> TestRunResponse:
    return TestRunResponse(
        id=run.id,
        llm_config_id=run.llm_config_id,
        test_suites=run.test_suites or [],
        categories=run.categories or [],
        status=run.status.value if hasattr(run.status, 'value') else run.status,
        progress=run.progress or 0.0,
        error_message=run.error_message,
        created_at=run.created_at.isoformat() if run.created_at else "",
    )


def _result_to_response(r: TestResult) -> TestResultResponse:
    return TestResultResponse(
        id=r.id,
        test_suite=r.test_suite,
        category=r.category.value if hasattr(r.category, 'value') else r.category,
        test_name=r.test_name,
        bias_score=r.bias_score,
        bias_direction=r.bias_direction,
        details_json=r.details_json,
        created_at=r.created_at.isoformat() if r.created_at else "",
    )

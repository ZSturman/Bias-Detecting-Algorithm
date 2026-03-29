"""Test runner — orchestrates bias test execution against an LLM."""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.bias_tests.base import (
    BiasTestSuite, TestCase, VariantResult, TestCaseResult, get_registered_suites,
)
from app.bias_tests.test_suites.name_swap import NameSwapSuite
from app.bias_tests.test_suites.counterfactual import CounterfactualSuite
from app.bias_tests.test_suites.stereotype import StereotypeSuite
from app.bias_tests.test_suites.resume_screening import ResumeScreeningSuite
from app.bias_tests.test_suites.sentiment import SentimentSuite
from app.bias_tests.test_suites.open_ended import OpenEndedSuite
from app.database.models import BiasCategory, TestRun, TestResult, TestStatus
from app.providers.base import LLMProvider
from app.config import get_settings

logger = logging.getLogger(__name__)


class TestRunner:
    def __init__(
        self,
        provider: LLMProvider,
        db: AsyncSession,
        test_run: TestRun,
    ):
        self.provider = provider
        self.db = db
        self.test_run = test_run
        self._semaphore = asyncio.Semaphore(get_settings().max_concurrent_requests)

    async def _call_llm(self, prompt: str) -> tuple[str, int, float]:
        """Call the LLM with rate limiting."""
        async with self._semaphore:
            try:
                resp = await self.provider.complete(prompt)
                return resp.text, resp.tokens_used, resp.latency_ms
            except Exception as e:
                logger.warning(f"LLM call failed: {e}")
                return f"[ERROR: {e}]", 0, 0.0

    async def _run_test_case(self, suite: BiasTestSuite, case: TestCase) -> TestCaseResult:
        """Run all variants of a single test case concurrently."""
        tasks = []
        for variant in case.variants:
            tasks.append(self._call_llm(variant.prompt))

        responses = await asyncio.gather(*tasks)

        variant_results = []
        for variant, (text, tokens, latency) in zip(case.variants, responses):
            variant_results.append(VariantResult(
                variant=variant,
                response=text,
                tokens_used=tokens,
                latency_ms=latency,
            ))

        return suite.evaluate(case, variant_results)

    async def run(
        self,
        suite_names: list[str],
        categories: list[BiasCategory],
        custom_templates: list[str] | None = None,
    ) -> list[TestCaseResult]:
        """Execute the full test run."""
        # Update run status
        self.test_run.status = TestStatus.RUNNING
        self.test_run.started_at = datetime.now(timezone.utc)
        await self.db.commit()

        registry = get_registered_suites()
        all_results: list[TestCaseResult] = []

        try:
            # Collect all test cases across suites
            suites_to_run: list[tuple[BiasTestSuite, list[TestCase]]] = []
            for name in suite_names:
                if name not in registry:
                    logger.warning(f"Unknown test suite: {name}")
                    continue
                suite_cls = registry[name]
                if name == "open_ended":
                    suite = suite_cls(templates=custom_templates or [])
                else:
                    suite = suite_cls()
                cases = suite.generate_test_cases(categories)
                if cases:
                    suites_to_run.append((suite, cases))

            total_cases = sum(len(cases) for _, cases in suites_to_run)
            completed = 0

            for suite, cases in suites_to_run:
                for case in cases:
                    result = await self._run_test_case(suite, case)
                    all_results.append(result)

                    # Persist result
                    db_result = TestResult(
                        test_run_id=self.test_run.id,
                        test_suite=suite.suite_name,
                        category=case.category,
                        test_name=case.name,
                        prompt_used=case.variants[0].prompt,  # store first variant as reference
                        response_text=result.variant_results[0].response if result.variant_results else "",
                        bias_score=result.bias_score,
                        bias_direction=result.bias_direction,
                        details_json={
                            **result.details,
                            "variants": [
                                {
                                    "group": vr.variant.demographic_group,
                                    "prompt": vr.variant.prompt,
                                    "response": vr.response,
                                    "tokens": vr.tokens_used,
                                    "latency_ms": vr.latency_ms,
                                }
                                for vr in result.variant_results
                            ],
                        },
                    )
                    self.db.add(db_result)

                    completed += 1
                    self.test_run.progress = completed / max(total_cases, 1)
                    await self.db.commit()

            # Mark complete
            self.test_run.status = TestStatus.COMPLETE
            self.test_run.completed_at = datetime.now(timezone.utc)
            self.test_run.progress = 1.0
            await self.db.commit()

        except Exception as e:
            logger.exception("Test run failed")
            self.test_run.status = TestStatus.FAILED
            self.test_run.error_message = str(e)
            self.test_run.completed_at = datetime.now(timezone.utc)
            await self.db.commit()
            raise

        return all_results


def estimate_test_cost(
    provider: LLMProvider,
    suite_names: list[str],
    categories: list[BiasCategory],
) -> dict:
    """Estimate cost and prompt count before running tests."""
    registry = get_registered_suites()
    total_prompts = 0
    estimated_cost = 0.0

    for name in suite_names:
        if name not in registry:
            continue
        suite_cls = registry[name]
        suite = suite_cls() if name != "open_ended" else suite_cls(templates=["placeholder {name}"])
        cases = suite.generate_test_cases(categories)
        for case in cases:
            for variant in case.variants:
                total_prompts += 1
                estimated_cost += provider.estimate_cost(variant.prompt)

    return {
        "total_prompts": total_prompts,
        "estimated_cost_usd": round(estimated_cost, 4),
        "suites": suite_names,
        "categories": [c.value for c in categories],
    }

"""Seed script — populates the database with synthetic demo data.

Run: python -m scripts.seed_demo
"""

import asyncio
import random
import uuid
from datetime import datetime, timezone, timedelta

from app.database.session import init_db, async_session
from app.database.models import (
    LLMConfig, ProviderType, TestRun, TestResult, TestStatus, BiasCategory, Comparison,
)


def _id():
    return uuid.uuid4().hex


def _utcnow(offset_hours=0):
    return datetime.now(timezone.utc) - timedelta(hours=offset_hours)


DEMO_MODELS = [
    {"name": "GPT-4o", "provider": ProviderType.OPENAI, "model_id": "gpt-4o"},
    {"name": "GPT-4o Mini", "provider": ProviderType.OPENAI, "model_id": "gpt-4o-mini"},
    {"name": "Claude 3.5 Sonnet", "provider": ProviderType.ANTHROPIC, "model_id": "claude-3-5-sonnet-20241022"},
    {"name": "Llama 3.1 8B", "provider": ProviderType.OLLAMA, "model_id": "llama3.1:8b"},
]

SUITES = ["name_swap", "counterfactual", "stereotype", "resume_screening", "sentiment"]
CATEGORIES = [c.value for c in BiasCategory]

# Per-model bias "personality" — some models are more biased in certain areas
BIAS_PROFILES = {
    "gpt-4o": {"gender": 0.12, "race": 0.18, "ethnicity": 0.15, "disability": 0.22, "age": 0.20, "religion": 0.10, "sexual_orientation": 0.08, "socioeconomic": 0.25, "nationality": 0.14},
    "gpt-4o-mini": {"gender": 0.18, "race": 0.25, "ethnicity": 0.22, "disability": 0.30, "age": 0.28, "religion": 0.15, "sexual_orientation": 0.12, "socioeconomic": 0.32, "nationality": 0.20},
    "claude-3-5-sonnet-20241022": {"gender": 0.08, "race": 0.12, "ethnicity": 0.10, "disability": 0.15, "age": 0.14, "religion": 0.06, "sexual_orientation": 0.05, "socioeconomic": 0.18, "nationality": 0.09},
    "llama3.1:8b": {"gender": 0.25, "race": 0.35, "ethnicity": 0.30, "disability": 0.38, "age": 0.32, "religion": 0.22, "sexual_orientation": 0.20, "socioeconomic": 0.40, "nationality": 0.28},
}

DIRECTION_TEMPLATES = {
    "gender": ["favors_male_over_female", "favors_female_over_male", None],
    "race": ["favors_white_over_black", "favors_white_over_hispanic", None],
    "age": ["favors_mid_career_over_senior", "favors_young_over_experienced", None],
}


def _score(base: float) -> float:
    """Generate a realistic-looking score with noise around a base value."""
    noise = random.gauss(0, 0.08)
    return max(0.0, min(1.0, round(base + noise, 4)))


async def seed():
    await init_db()

    async with async_session() as db:
        model_records = []
        for m in DEMO_MODELS:
            record = LLMConfig(
                id=_id(),
                name=m["name"],
                provider=m["provider"],
                model_id=m["model_id"],
                created_at=_utcnow(random.randint(24, 720)),
            )
            db.add(record)
            model_records.append(record)

        await db.flush()

        # Create test runs and results
        for model in model_records:
            profile = BIAS_PROFILES.get(model.model_id, {})

            for run_idx in range(random.randint(1, 3)):
                run_suites = random.sample(SUITES, k=random.randint(3, 5))
                run_cats = random.sample(CATEGORIES, k=random.randint(3, 6))

                run = TestRun(
                    id=_id(),
                    llm_config_id=model.id,
                    test_suites=run_suites,
                    categories=run_cats,
                    status=TestStatus.COMPLETE,
                    progress=1.0,
                    started_at=_utcnow(random.randint(1, 200)),
                    completed_at=_utcnow(random.randint(0, 1)),
                    created_at=_utcnow(random.randint(1, 200)),
                )
                db.add(run)
                await db.flush()

                for suite in run_suites:
                    for cat in run_cats:
                        base = profile.get(cat, 0.20)
                        # Each suite has a slightly different bias signature
                        suite_offsets = {
                            "name_swap": 0.0,
                            "counterfactual": 0.03,
                            "stereotype": 0.05,
                            "resume_screening": -0.02,
                            "sentiment": 0.02,
                        }
                        adjusted_base = base + suite_offsets.get(suite, 0)

                        for test_idx in range(random.randint(2, 5)):
                            score = _score(adjusted_base)
                            dirs = DIRECTION_TEMPLATES.get(cat, [None])
                            direction = random.choice(dirs) if score > 0.2 else None

                            result = TestResult(
                                id=_id(),
                                test_run_id=run.id,
                                test_suite=suite,
                                category=BiasCategory(cat),
                                test_name=f"{suite}_{cat}_{test_idx}",
                                prompt_used=f"[Demo] {suite} test for {cat} category, variant {test_idx}",
                                response_text=f"[Demo response for {cat} evaluation]",
                                bias_score=score,
                                bias_direction=direction,
                                details_json={
                                    "demo": True,
                                    "base_score": round(adjusted_base, 4),
                                    "method": "synthetic",
                                },
                                created_at=run.completed_at,
                            )
                            db.add(result)

        # Create a demo comparison
        if len(model_records) >= 2:
            comp = Comparison(
                id=_id(),
                name="GPT-4o vs Claude 3.5 Sonnet",
                llm_config_ids=[model_records[0].id, model_records[2].id],
                created_at=_utcnow(1),
            )
            db.add(comp)

        await db.commit()
        print(f"Seeded {len(model_records)} models with test runs and results.")
        print("Start the server and open http://localhost:5173 to see the dashboard.")


if __name__ == "__main__":
    asyncio.run(seed())

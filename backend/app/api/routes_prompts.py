"""API routes for prompt rewriting, suggestions, and template management."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Prompt, PromptSource
from app.database.session import get_db
from app.prompt_engine.rewriter import rewrite_prompt, suggest_prompts
from app.prompt_engine.templates import get_templates, get_template_categories

router = APIRouter()


class RewriteRequest(BaseModel):
    prompt: str


class SuggestRequest(BaseModel):
    task_description: str


@router.post("/rewrite")
async def rewrite(body: RewriteRequest, db: AsyncSession = Depends(get_db)):
    result = await rewrite_prompt(body.prompt)

    # Save original prompt
    original = Prompt(
        text=body.prompt,
        source=PromptSource.USER,
        bias_flags=result.get("bias_flags", []),
    )
    db.add(original)
    await db.flush()

    # Save rewritten prompt if different
    if result["rewritten"] != body.prompt:
        rewritten = Prompt(
            text=result["rewritten"],
            source=PromptSource.REWRITE,
            parent_id=original.id,
            rewrite_explanation=result.get("explanation", ""),
            bias_flags=[],
        )
        db.add(rewritten)

    await db.commit()
    return result


@router.post("/suggest")
async def suggest(body: SuggestRequest):
    return await suggest_prompts(body.task_description)


@router.get("/templates")
async def list_templates(category: str | None = None):
    return get_templates(category)


@router.get("/templates/categories")
async def list_template_categories():
    return get_template_categories()

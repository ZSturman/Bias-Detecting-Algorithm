"""API routes for LLM model configuration management."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import LLMConfig, ProviderType
from app.database.session import get_db
from app.providers.registry import ProviderRegistry

router = APIRouter()


class LLMConfigCreate(BaseModel):
    name: str
    provider: ProviderType
    model_id: str
    api_key_ref: str | None = None
    endpoint_url: str | None = None
    config_json: dict | None = None


class LLMConfigResponse(BaseModel):
    id: str
    name: str
    provider: str
    model_id: str
    endpoint_url: str | None
    config_json: dict | None
    created_at: str

    model_config = {"from_attributes": True}


@router.post("", response_model=LLMConfigResponse)
async def create_model(body: LLMConfigCreate, db: AsyncSession = Depends(get_db)):
    config = LLMConfig(
        name=body.name,
        provider=body.provider,
        model_id=body.model_id,
        api_key_ref=body.api_key_ref,
        endpoint_url=body.endpoint_url,
        config_json=body.config_json or {},
    )
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return _to_response(config)


@router.get("", response_model=list[LLMConfigResponse])
async def list_models(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LLMConfig).order_by(LLMConfig.created_at.desc()))
    return [_to_response(m) for m in result.scalars().all()]


@router.get("/{model_id}", response_model=LLMConfigResponse)
async def get_model(model_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, model_id)
    if not config:
        raise HTTPException(404, "Model configuration not found")
    return _to_response(config)


@router.delete("/{model_id}")
async def delete_model(model_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, model_id)
    if not config:
        raise HTTPException(404, "Model configuration not found")
    ProviderRegistry.clear(model_id)
    await db.delete(config)
    await db.commit()
    return {"status": "deleted"}


@router.post("/{model_id}/validate")
async def validate_model(model_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, model_id)
    if not config:
        raise HTTPException(404, "Model configuration not found")
    provider = ProviderRegistry.get(config)
    is_valid = await provider.validate_connection()
    return {"model_id": model_id, "valid": is_valid}


def _to_response(config: LLMConfig) -> LLMConfigResponse:
    return LLMConfigResponse(
        id=config.id,
        name=config.name,
        provider=config.provider.value if hasattr(config.provider, 'value') else config.provider,
        model_id=config.model_id,
        endpoint_url=config.endpoint_url,
        config_json=config.config_json,
        created_at=config.created_at.isoformat() if config.created_at else "",
    )

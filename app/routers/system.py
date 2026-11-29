"""系统配置接口：模型配置与运行参数。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_role
from app.core.response import ok
from app.models.logs import ModelConfig
from app.models._enums import MODEL_STAGES
from app.core.security import encrypt, mask_value
from app.services.service_common import get_or_404

router = APIRouter(prefix="/api", tags=["系统配置"])


@router.get("/model-configs", summary="查看模型配置", description="列出各阶段使用的 AI 模型配置，密钥脱敏显示。仅管理员可用。")
def list_model_configs(db: Session = Depends(get_db), _: dict = Depends(require_role("admin"))):
    return ok([{
        "id": c.id, "stage": c.stage, "provider": c.provider,
        "model_name": c.model_name, "temperature": float(c.temperature),
        "max_tokens": c.max_tokens,
        "api_key": mask_value(c.api_key_encrypted) if c.api_key_encrypted else None,
    } for c in db.query(ModelConfig).all()])


@router.put("/model-configs", summary="保存模型配置", description="新增或修改某阶段的 AI 模型配置，密钥加密存储。仅管理员可用。")
def upsert_model_config(
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    stage = payload.get("stage")
    if stage not in MODEL_STAGES:
        from app.core.response import APIError
        raise APIError(400, f"stage 必须是 {MODEL_STAGES} 之一")
    config = db.query(ModelConfig).filter(ModelConfig.stage == stage).first()
    if not config:
        config = ModelConfig(stage=stage, provider="", model_name="")
        db.add(config)
    for key in ("provider", "model_name", "temperature", "max_tokens"):
        if key in payload:
            setattr(config, key, payload[key])
    if payload.get("api_key"):
        config.api_key_encrypted = encrypt(payload["api_key"])
    db.commit()
    db.refresh(config)
    return ok({
        "id": config.id, "stage": config.stage, "provider": config.provider,
        "model_name": config.model_name,
    })

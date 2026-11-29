"""接口集合、接口定义、OpenAPI 导入与调试接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import APIError, ok
from app.models.api import ApiCollection, ApiInfo
from app.schemas.api import ApiImportRequest
from app.services import api_service, service_common

router = APIRouter(prefix="/api", tags=["接口管理"])


@router.get("/projects/{project_id}/collections", summary="查看接口集合", description="列出该项目下的所有接口集合（分组）。")
def list_collections(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([{
        "id": c.id, "project_id": c.project_id, "name": c.name,
        "source": c.source, "status": c.status, "created_at": c.created_at,
    } for c in api_service.list_collections(db, project_id)])


@router.post("/projects/{project_id}/collections", summary="新建接口集合", description="创建一个新的接口分组，用于归类接口。")
def create_collection(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    collection = api_service.create_collection(
        db, project_id, payload["name"], payload.get("description"), payload.get("source", "manual")
    )
    return ok({"id": collection.id, "name": collection.name})


@router.put("/collections/{collection_id}", summary="修改接口集合", description="修改接口集合的名称与描述。")
def update_collection(
    collection_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    collection = service_common.get_or_404(db, ApiCollection, collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    for key in ("name", "description"):
        if key in payload:
            setattr(collection, key, payload[key])
    db.commit()
    return ok({"id": collection.id, "name": collection.name})


@router.delete("/collections/{collection_id}", summary="删除接口集合", description="删除指定的接口集合。需测试负责人及以上角色。")
def delete_collection(
    collection_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    collection = service_common.get_or_404(db, ApiCollection, collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    db.delete(collection)
    db.commit()
    return ok({"deleted": True})


@router.get("/collections/{collection_id}/apis", summary="查看接口列表", description="列出某个接口集合下的所有接口定义。")
def list_apis(collection_id: int, project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    collection = service_common.get_or_404(db, ApiCollection, collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    return ok([{
        "id": a.id, "collection_id": a.collection_id, "name": a.name,
        "method": a.method, "path": a.path, "created_at": a.created_at,
    } for a in db.query(ApiInfo).filter(ApiInfo.collection_id == collection_id).all()])


@router.post("/collections/{collection_id}/apis", summary="新建接口", description="在集合中手动新增一个接口定义。")
def create_api(
    collection_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    api = api_service.create_api(db, project_id, collection_id, payload)
    return ok({"id": api.id, "name": api.name})


@router.put("/apis/{api_id}", summary="修改接口", description="修改接口的请求方法、地址、请求头、报文等定义。")
def update_api(
    api_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    api = service_common.get_or_404(db, ApiInfo, api_id, "接口定义")
    collection = service_common.get_or_404(db, ApiCollection, api.collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    for key in ("name", "method", "path", "headers", "query_params", "body_type", "body_content", "extractors"):
        if key in payload:
            setattr(api, key, payload[key])
    db.commit()
    return ok({"id": api.id, "name": api.name})


@router.delete("/apis/{api_id}", summary="删除接口", description="删除指定的接口定义。需测试负责人及以上角色。")
def delete_api(
    api_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    api = service_common.get_or_404(db, ApiInfo, api_id, "接口定义")
    collection = service_common.get_or_404(db, ApiCollection, api.collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    db.delete(api)
    db.commit()
    return ok({"deleted": True})


@router.post("/projects/{project_id}/apis/import", summary="导入 OpenAPI 文档", description="粘贴 OpenAPI/Swagger 文档内容，批量导入接口与接口用例。")
def import_apis(
    project_id: int,
    payload: ApiImportRequest,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    collection, count = api_service.import_openapi(db, project_id, payload.model_dump())
    return ok({
        "collection_id": collection.id, "api_count": count,
        "case_count": count, "status": collection.status,
    })


@router.post("/apis/debug", summary="调试接口", description="按定义发送一次真实请求，查看响应报文与耗时，便于调试。")
def debug_api(project_id: int, payload: dict, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok(api_service.debug_api(db, project_id, payload))

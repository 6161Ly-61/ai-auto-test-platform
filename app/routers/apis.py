"""接口集合、接口定义、OpenAPI 导入与调试接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import APIError, ok
from app.models.api import ApiCollection, ApiInfo
from app.schemas.api import ApiImportRequest
from app.services import api_service, service_common

router = APIRouter(prefix="/api")


@router.get("/projects/{project_id}/collections")
def list_collections(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([{
        "id": c.id, "project_id": c.project_id, "name": c.name,
        "source": c.source, "status": c.status, "created_at": c.created_at,
    } for c in api_service.list_collections(db, project_id)])


@router.post("/projects/{project_id}/collections")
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


@router.put("/collections/{collection_id}")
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


@router.delete("/collections/{collection_id}")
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


@router.get("/collections/{collection_id}/apis")
def list_apis(collection_id: int, project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    collection = service_common.get_or_404(db, ApiCollection, collection_id, "接口集合")
    service_common.ensure_project_access(db, project_id, collection)
    return ok([{
        "id": a.id, "collection_id": a.collection_id, "name": a.name,
        "method": a.method, "path": a.path, "created_at": a.created_at,
    } for a in db.query(ApiInfo).filter(ApiInfo.collection_id == collection_id).all()])


@router.post("/collections/{collection_id}/apis")
def create_api(
    collection_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    api = api_service.create_api(db, project_id, collection_id, payload)
    return ok({"id": api.id, "name": api.name})


@router.put("/apis/{api_id}")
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


@router.delete("/apis/{api_id}")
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


@router.post("/projects/{project_id}/apis/import")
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


@router.post("/apis/debug")
def debug_api(project_id: int, payload: dict, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok(api_service.debug_api(db, project_id, payload))

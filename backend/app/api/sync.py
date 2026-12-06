from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbSession, StoreCtx
from app.models import utcnow
from app.schemas import SyncPullOut, SyncPushIn, SyncPushOut
from app.services import sync as sync_service

router = APIRouter(tags=["Synchronisation"])


@router.post("/sync/push", response_model=SyncPushOut)
def push(data: SyncPushIn, user: CurrentUser, db: DbSession) -> SyncPushOut:
    """Reçoit un lot d'opérations hors ligne. Idempotent par `op_id`."""
    results = sync_service.push(db, user, data.device_id, data.operations)
    return SyncPushOut(results=results, server_time=utcnow())


@router.get("/stores/{store_id}/sync/pull", response_model=SyncPullOut)
def pull(access: StoreCtx, db: DbSession, since: int = Query(default=0, ge=0)) -> SyncPullOut:
    """Renvoie tout ce qui a changé dans la boutique depuis le curseur `since`."""
    return sync_service.pull(db, access, since)

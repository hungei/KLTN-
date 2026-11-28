from fastapi import APIRouter, Depends
from app.services.data_store import store
from app.api.routes.auth import require_admin

router = APIRouter()

@router.get("/summary")
def get_analytics_summary(_admin=Depends(require_admin)):
    return store.get_analytics_summary()


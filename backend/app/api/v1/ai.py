from fastapi import APIRouter, Depends

from app.api.deps import current_user, get_orch

router = APIRouter(prefix="/ai", tags=["ai"], dependencies=[Depends(current_user)])


@router.get("/health")
async def health(orch=Depends(get_orch)):
    h = orch.health()
    return {"provider": h.get("provider"), "model": h.get("model"), "loaded": h.get("loaded"), "device": h.get("device"), "ok": bool(h.get("loaded")) and not h.get("error")}

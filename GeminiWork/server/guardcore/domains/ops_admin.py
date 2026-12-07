"""Lab Ops Admin domain (F5.6): aggregate operational metrics ONLY — zero PII!"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth_guards import require_admin
from ..database import db_dependency
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, ActivityEvent, KidProfile, LedgerEntry, PairedDevice

router = APIRouter(prefix="/ops", tags=["ops-admin"])


@router.get("/metrics")
def ops_metrics(
    _admin: Account = Depends(require_admin),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    active_devs = list(db.scalars(select(PairedDevice.id).where(PairedDevice.revoked.is_(False))))
    live_ws = sum(1 for did in active_devs if core.broker.device_online(did))
    return {
        "accounts_total": db.scalar(select(func.count()).select_from(Account)) or 0,
        "kids_total": db.scalar(select(func.count()).select_from(KidProfile)) or 0,
        "devices_active": len(active_devs),
        "devices_online_ws": live_ws,
        "events_count": db.scalar(select(func.count()).select_from(ActivityEvent)) or 0,
        "ledger_count": db.scalar(select(func.count()).select_from(LedgerEntry)) or 0,
        "retention_days": core.settings.retention_days,
        "policy_public_key": core.signer.public_key_b64(),
    }

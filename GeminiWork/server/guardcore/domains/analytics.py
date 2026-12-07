"""Analytics & tamper-evident Audit Ledger domain (F3.2, F3.6, F4.4)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth_guards import owned_kid, require_parent
from ..database import db_dependency
from ..ledger import FRIENDLY_EVENT_VI, verify_ledger
from ..reporting import build_shared_analytics, export_csv_bytes, export_pdf_bytes
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, KidProfile, LedgerEntry

router = APIRouter(tags=["analytics"])


@router.get("/analytics/{kid_id}")
def kid_analytics(
    kid_id: int,
    days: int = Query(7, ge=1, le=90),
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    return build_shared_analytics(db, kid.id, days, core.settings.tz_offset_min)


@router.get("/analytics/{kid_id}/export.csv")
def export_csv(
    kid_id: int,
    days: int = Query(7, ge=1, le=90),
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    blob = export_csv_bytes(db, kid, days, core.settings.tz_offset_min)
    return Response(
        blob,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="openguard-report-{days}d-kid{kid.id}.csv"'},
    )


@router.get("/analytics/{kid_id}/export.pdf")
def export_pdf(
    kid_id: int,
    days: int = Query(7, ge=1, le=90),
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    blob = export_pdf_bytes(db, kid, days, core.settings.tz_offset_min)
    return Response(
        blob,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="openguard-report-{days}d-kid{kid.id}.pdf"'},
    )


@router.get("/ledger")
def list_ledger(
    kid_id: int | None = None,
    prefix: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    q = select(LedgerEntry).where(LedgerEntry.account_id == guardian.id)
    if kid_id:
        q = q.where(LedgerEntry.kid_id == kid_id)
    if prefix:
        q = q.where(LedgerEntry.event_code.startswith(prefix, autoescape=True))
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(LedgerEntry.id.desc()).offset((page - 1) * page_size).limit(page_size))
    names = {k.id: k.nickname for k in db.scalars(select(KidProfile).where(KidProfile.account_id == guardian.id))}
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "ts": r.ts.isoformat(timespec="seconds") + "Z",
                "actor_kind": r.actor_kind,
                "ip": r.ip,
                "event_code": r.event_code,
                "label": FRIENDLY_EVENT_VI.get(r.event_code, r.event_code),
                "kid_id": r.kid_id,
                "kid_name": names.get(r.kid_id or -1, ""),
                "subject_ref": r.subject_ref,
                "after_json": r.after_json,
                "hash_short": r.entry_hash[:12],
            }
            for r in rows
        ],
    }


@router.get("/ledger/verify")
def check_ledger(guardian: Account = Depends(require_parent), db: Session = Depends(db_dependency)):
    return verify_ledger(db, guardian.id)

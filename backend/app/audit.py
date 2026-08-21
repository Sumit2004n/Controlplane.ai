from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog, utcnow


GENESIS = "GENESIS"


def _canonical(event: str, actor: str, interaction_id: str, metadata: dict, request_id: str) -> str:
    payload = {
        "event": event,
        "actor": actor,
        "interaction_id": interaction_id,
        "metadata": metadata or {},
        "request_id": request_id or "",
    }
    return json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))


def compute_hash(prev: str, canonical: str) -> str:
    return hashlib.sha256(f"{prev}|{canonical}".encode("utf-8")).hexdigest()


def append_audit(
    db: Session,
    *,
    event: str,
    actor: str,
    interaction_id: str = "",
    metadata: dict[str, Any] | None = None,
    request_id: str = "",
    commit: bool = False,
) -> AuditLog:
    last = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev = (last.entry_hash if last and last.entry_hash else GENESIS)
    meta = metadata or {}
    canonical = _canonical(event, actor, interaction_id, meta, request_id)
    entry = AuditLog(
        interaction_id=interaction_id,
        event=event,
        actor=actor,
        timestamp=utcnow(),
        metadata_json=meta,
        prev_hash=prev,
        entry_hash=compute_hash(prev, canonical),
        request_id=request_id,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry


def verify_chain(db: Session) -> dict[str, Any]:
    rows = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    prev = GENESIS
    broken_at = None
    for row in rows:
        canonical = _canonical(row.event, row.actor, row.interaction_id or "", row.metadata_json or {}, row.request_id or "")
        expected = compute_hash(prev, canonical)
        if not row.entry_hash or row.entry_hash != expected or (row.prev_hash or GENESIS) != prev:
            broken_at = row.id
            break
        prev = row.entry_hash
    return {
        "ok": broken_at is None,
        "entries": len(rows),
        "broken_at": broken_at,
        "head": prev if rows else GENESIS,
        "note": "Hash chain is tamper-evident for this database, not a legal WORM archive.",
    }


def backfill_hashes_if_needed(db: Session) -> None:
    missing = db.query(AuditLog).filter((AuditLog.entry_hash == "") | (AuditLog.entry_hash.is_(None))).count()
    if missing == 0 and db.query(AuditLog).count() > 0:
        first = db.query(AuditLog).order_by(AuditLog.id.asc()).first()
        if first and first.prev_hash:
            return
    rows = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    prev = GENESIS
    for row in rows:
        canonical = _canonical(row.event, row.actor, row.interaction_id or "", row.metadata_json or {}, row.request_id or "")
        row.prev_hash = prev
        row.entry_hash = compute_hash(prev, canonical)
        prev = row.entry_hash
    if rows:
        db.commit()

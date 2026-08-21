from __future__ import annotations

from sqlalchemy import inspect, text

from app.database.session import engine


COLUMN_DDL = {
    "policies": {
        "org_id": "INTEGER",
        "fail_mode": "VARCHAR(16) DEFAULT 'closed'",
        "enforcement_mode": "VARCHAR(16) DEFAULT 'enforce'",
        "version": "INTEGER DEFAULT 1",
    },
    "documents": {"org_id": "INTEGER"},
    "interactions": {
        "org_id": "INTEGER",
        "control_decision": "VARCHAR(32) DEFAULT ''",
        "enforcement_mode": "VARCHAR(16) DEFAULT 'enforce'",
        "policy_version": "INTEGER DEFAULT 1",
        "actor": "VARCHAR(160) DEFAULT 'system'",
        "request_id": "VARCHAR(64) DEFAULT ''",
    },
    "audit_logs": {
        "prev_hash": "VARCHAR(64) DEFAULT ''",
        "entry_hash": "VARCHAR(64) DEFAULT ''",
        "request_id": "VARCHAR(64) DEFAULT ''",
    },
}


def migrate_sqlite() -> None:
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table, cols in COLUMN_DDL.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in inspect(engine).get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))

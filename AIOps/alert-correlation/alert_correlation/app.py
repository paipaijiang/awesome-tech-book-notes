"""FastAPI adapter for the alert-correlation teaching project.

SQLite stores accepted alerts and resolved alert-instance events. The
in-memory engine is rebuilt from these records on startup. This is a
single-process learning design, not a distributed production event store.
"""
from __future__ import annotations

import copy
import json
import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from .engine import CorrelationEngine
from .models import Alert
from .prometheus_webhook import parse_alertmanager_webhook


class AlertRequest(BaseModel):
    source_id: str = Field(min_length=1, max_length=200)
    app_id: str = Field(min_length=1, max_length=200)
    resource: str = Field(min_length=1, max_length=500)
    alert_name: str = Field(min_length=1, max_length=200)
    starts_at: datetime
    labels: dict[str, str] = Field(default_factory=dict)


class ResolveRequest(BaseModel):
    resolved_at: datetime


def _to_alert(payload: dict[str, Any]) -> Alert:
    starts_at = datetime.fromisoformat(payload["starts_at"].replace("Z", "+00:00"))
    return Alert(
        source_id=payload["source_id"],
        app_id=payload["app_id"],
        resource=payload["resource"],
        alert_name=payload["alert_name"],
        starts_at=starts_at,
        labels=payload.get("labels", {}),
    )


def _alert_payload(alert: Alert) -> dict[str, Any]:
    return {
        "source_id": alert.source_id,
        "app_id": alert.app_id,
        "resource": alert.resource,
        "alert_name": alert.alert_name,
        "starts_at": alert.starts_at.isoformat(),
        "labels": alert.labels,
    }


def _incident_payload(incident: Any) -> dict[str, Any]:
    return {
        "incident_id": incident.incident_id,
        "status": incident.status,
        "created_at": incident.created_at.isoformat(),
        "last_seen_at": incident.last_seen_at.isoformat(),
        "resolved_at": incident.resolved_at.isoformat() if incident.resolved_at else None,
        "alert_count": len(incident.alerts),
        "app_ids": sorted(incident.app_ids),
        "alerts": [_alert_payload(alert) for alert in incident.alerts],
    }


def create_app(
    db_path: str | Path | None = None,
    *,
    window_seconds: int = 600,
    threshold: int = 45,
) -> FastAPI:
    database = Path(db_path or os.getenv("ALERT_DB_PATH", "alert-correlation.db"))
    engine = CorrelationEngine(window_seconds=window_seconds, threshold=threshold)
    lock = RLock()

    def connect() -> sqlite3.Connection:
        database.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def db_connection():
        connection = connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        with db_connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS accepted_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT NOT NULL UNIQUE,
                    payload TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS resolved_alerts (
                    source_id TEXT PRIMARY KEY,
                    resolved_at TEXT NOT NULL
                )
                """
            )
            rows = connection.execute(
                "SELECT payload FROM accepted_alerts ORDER BY id"
            ).fetchall()
            resolved_rows = connection.execute(
                "SELECT source_id, resolved_at FROM resolved_alerts ORDER BY rowid"
            ).fetchall()

        for row in rows:
            engine.process(_to_alert(json.loads(row["payload"])))
        # Reapply resolution events after replaying all original firing alerts.
        for row in resolved_rows:
            try:
                engine.resolve(
                    row["source_id"],
                    datetime.fromisoformat(row["resolved_at"]),
                )
            except KeyError:
                # Ignore orphaned resolution rows rather than failing startup.
                continue
        application.state.engine = engine
        yield

    application = FastAPI(
        title="Alert Correlation API",
        version="0.2.0",
        description="教学用告警接入、去重、关联、恢复与事件查询 API",
        lifespan=lifespan,
    )

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.post("/alerts", status_code=202)
    def receive_alert(request: AlertRequest) -> dict[str, Any]:
        nonlocal engine
        if request.starts_at.tzinfo is None or request.starts_at.utcoffset() is None:
            raise HTTPException(status_code=422, detail="starts_at must include a timezone")
        try:
            alert = Alert(**request.model_dump())
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        with lock:
            candidate_engine = copy.deepcopy(engine)
            result = candidate_engine.process(alert)
            if result.action != "DUPLICATE":
                payload = json.dumps(_alert_payload(alert), ensure_ascii=False)
                try:
                    with db_connection() as connection:
                        connection.execute(
                            "INSERT INTO accepted_alerts(source_id, payload) VALUES (?, ?)",
                            (alert.source_id, payload),
                        )
                except sqlite3.IntegrityError as exc:
                    raise HTTPException(status_code=409, detail="source_id already exists") from exc
                except sqlite3.Error as exc:
                    raise HTTPException(status_code=503, detail="alert persistence failed") from exc

            engine = candidate_engine
            application.state.engine = engine
            return result.as_dict()

    @application.post("/alerts/{source_id}/resolve")
    def resolve_alert(source_id: str, request: ResolveRequest) -> dict[str, Any]:
        nonlocal engine
        if request.resolved_at.tzinfo is None or request.resolved_at.utcoffset() is None:
            raise HTTPException(status_code=422, detail="resolved_at must include a timezone")

        with lock:
            candidate_engine = copy.deepcopy(engine)
            try:
                result = candidate_engine.resolve(source_id, request.resolved_at)
            except KeyError as exc:
                raise HTTPException(status_code=404, detail="alert source_id not found") from exc

            if result["changed"]:
                try:
                    with db_connection() as connection:
                        connection.execute(
                            """
                            INSERT OR IGNORE INTO resolved_alerts(source_id, resolved_at)
                            VALUES (?, ?)
                            """,
                            (source_id, request.resolved_at.isoformat()),
                        )
                except sqlite3.Error as exc:
                    raise HTTPException(status_code=503, detail="resolution persistence failed") from exc

            engine = candidate_engine
            application.state.engine = engine
            return result


    @application.post("/webhooks/alertmanager", status_code=202)
    def receive_alertmanager_webhook(payload: dict[str, Any]) -> dict[str, Any]:
        """Accept a native Alertmanager webhook and apply each valid alert."""
        nonlocal engine
        try:
            batch = parse_alertmanager_webhook(payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        with lock:
            candidate_engine = copy.deepcopy(engine)
            accepted_payloads: list[tuple[str, str]] = []
            resolved_payloads: list[tuple[str, str]] = []
            errors = list(batch.errors)
            accepted = 0
            duplicates = 0
            resolved = 0

            # Process firing records first so same-batch resolutions can match.
            for alert in batch.alerts:
                try:
                    result = candidate_engine.process(alert)
                    if result.action == "DUPLICATE":
                        duplicates += 1
                    else:
                        accepted += 1
                        accepted_payloads.append((
                            alert.source_id,
                            json.dumps(_alert_payload(alert), ensure_ascii=False),
                        ))
                except (TypeError, ValueError) as exc:
                    errors.append(f"firing {alert.source_id}: {exc}")

            for source_id in batch.resolved_source_ids:
                try:
                    resolved_at = datetime.now().astimezone()
                    result = candidate_engine.resolve(source_id, resolved_at)
                    if result["changed"]:
                        resolved += 1
                        resolved_payloads.append((source_id, resolved_at.isoformat()))
                except KeyError:
                    errors.append(f"resolved {source_id}: source_id not found")
                except (TypeError, ValueError) as exc:
                    errors.append(f"resolved {source_id}: {exc}")

            try:
                with db_connection() as connection:
                    for source_id, alert_json in accepted_payloads:
                        connection.execute(
                            "INSERT INTO accepted_alerts(source_id, payload) VALUES (?, ?)",
                            (source_id, alert_json),
                        )
                    for source_id, resolved_at in resolved_payloads:
                        connection.execute(
                            """
                            INSERT OR IGNORE INTO resolved_alerts(source_id, resolved_at)
                            VALUES (?, ?)
                            """,
                            (source_id, resolved_at),
                        )
            except sqlite3.Error as exc:
                raise HTTPException(status_code=503, detail="webhook persistence failed") from exc

            engine = candidate_engine
            application.state.engine = engine
            return {
                "accepted": accepted,
                "duplicates": duplicates,
                "resolved": resolved,
                "errors": errors,
            }

    @application.get("/incidents")
    def list_incidents(
        limit: int = Query(default=50, ge=1, le=200),
        status: str | None = Query(default=None, pattern="^(ACTIVE|RESOLVED)$"),
    ) -> dict[str, Any]:
        with lock:
            snapshot = list(engine.incidents)
        if status:
            snapshot = [item for item in snapshot if item.status == status]
        incidents = sorted(snapshot, key=lambda item: item.created_at, reverse=True)[:limit]
        return {
            "total": len(snapshot),
            "items": [_incident_payload(item) for item in incidents],
        }

    @application.get("/incidents/{incident_id}")
    def get_incident(incident_id: str) -> dict[str, Any]:
        with lock:
            for incident in engine.incidents:
                if incident.incident_id == incident_id:
                    return _incident_payload(incident)
        raise HTTPException(status_code=404, detail="incident not found")

    return application


app = create_app()

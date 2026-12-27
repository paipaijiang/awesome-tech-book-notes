"""Adapter for Prometheus Alertmanager webhook payloads.

Firing notifications become normalized Alert objects. Resolved notifications
produce source IDs that can be sent to the API's resolve endpoint.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .models import Alert


@dataclass
class WebhookBatch:
    alerts: list[Alert] = field(default_factory=list)
    resolved_source_ids: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _as_text(value: Any) -> str | None:
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        return text or None
    return None


def _parse_time(value: Any, field_name: str) -> datetime:
    text = _as_text(value)
    if not text:
        raise ValueError(f"missing {field_name}")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid {field_name}: {text}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must include a timezone")
    return parsed


def _stable_fingerprint(labels: dict[str, str], starts_at: datetime) -> str:
    canonical = json.dumps(
        {"labels": labels, "starts_at": starts_at.isoformat()},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _source_id(item: dict[str, Any], labels: dict[str, str]) -> str:
    starts_at = _parse_time(item.get("startsAt"), "startsAt")
    fingerprint = _as_text(item.get("fingerprint")) or _stable_fingerprint(labels, starts_at)
    return f"prometheus:{fingerprint}:{starts_at.isoformat()}"


def parse_alertmanager_webhook(payload: dict[str, Any]) -> WebhookBatch:
    """Parse one webhook body while preserving per-alert errors."""
    if not isinstance(payload, dict):
        raise ValueError("webhook payload must be an object")
    raw_alerts = payload.get("alerts")
    if not isinstance(raw_alerts, list):
        raise ValueError("webhook payload must contain an alerts array")

    batch = WebhookBatch()
    for index, item in enumerate(raw_alerts):
        try:
            if not isinstance(item, dict):
                raise ValueError("alert item must be an object")
            status = (_as_text(item.get("status")) or "firing").lower()
            raw_labels = item.get("labels") or {}
            if not isinstance(raw_labels, dict):
                raise ValueError("labels must be an object")
            labels = {
                str(key): str(value)
                for key, value in raw_labels.items()
                if _as_text(key) is not None and _as_text(value) is not None
            }

            source_id = _source_id(item, labels)
            if status == "resolved":
                batch.resolved_source_ids.append(source_id)
                continue
            if status != "firing":
                raise ValueError(f"unsupported alert status: {status}")

            app_id = (
                _as_text(labels.get("appid"))
                or _as_text(labels.get("app_id"))
                or _as_text(labels.get("service"))
            )
            resource = (
                _as_text(labels.get("instance"))
                or _as_text(labels.get("pod"))
                or _as_text(labels.get("container"))
                or _as_text(labels.get("namespace"))
            )
            alert_name = _as_text(labels.get("alertname"))
            if not app_id:
                raise ValueError("missing app label: appid/app_id/service")
            if not resource:
                raise ValueError("missing resource label: instance/pod/container/namespace")
            if not alert_name:
                raise ValueError("missing labels.alertname")

            batch.alerts.append(
                Alert(
                    source_id=source_id,
                    app_id=app_id,
                    resource=resource,
                    alert_name=alert_name,
                    starts_at=_parse_time(item.get("startsAt"), "startsAt"),
                    labels=labels,
                )
            )
        except (TypeError, ValueError) as exc:
            batch.errors.append(f"alerts[{index}]: {exc}")

    return batch

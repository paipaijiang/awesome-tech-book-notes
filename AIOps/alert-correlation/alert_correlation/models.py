"""Data models for the alert correlation example."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Alert:
    source_id: str
    app_id: str
    resource: str
    alert_name: str
    starts_at: datetime
    labels: dict[str, str] = field(default_factory=dict)
    fingerprint: str = ""

    def __post_init__(self) -> None:
        for name in ("source_id", "app_id", "resource", "alert_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.starts_at.tzinfo is None or self.starts_at.utcoffset() is None:
            raise ValueError("starts_at must be timezone-aware")
        if not isinstance(self.labels, dict):
            raise TypeError("labels must be a dictionary")
        if any(not isinstance(k, str) or not isinstance(v, str)
               for k, v in self.labels.items()):
            raise TypeError("label keys and values must be strings")


@dataclass
class Incident:
    incident_id: str
    created_at: datetime
    last_seen_at: datetime
    alerts: list[Alert] = field(default_factory=list)
    status: str = "ACTIVE"
    resolved_at: datetime | None = None

    @property
    def app_ids(self) -> set[str]:
        return {alert.app_id for alert in self.alerts}


@dataclass
class ProcessResult:
    action: str
    incident: Incident
    score: int
    reasons: list[str] = field(default_factory=list)
    duplicate_of: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "incident_id": self.incident.incident_id,
            "score": self.score,
            "reasons": list(self.reasons),
            "duplicate_of": self.duplicate_of,
        }

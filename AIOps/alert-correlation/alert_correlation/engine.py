"""In-memory alert deduplication, correlation, and resolution engine."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from .fingerprint import make_fingerprint
from .models import Alert, Incident, ProcessResult


@dataclass
class CorrelationEngine:
    window_seconds: int = 600
    threshold: int = 45

    def __post_init__(self) -> None:
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        if not 0 <= self.threshold <= 100:
            raise ValueError("threshold must be between 0 and 100")
        self.incidents: list[Incident] = []
        self._source_to_incident: dict[str, str] = {}
        self._resolved_sources: set[str] = set()
        self._counter = 0

    def process(self, alert: Alert) -> ProcessResult:
        """Process one alert; repeated source IDs are idempotent."""
        existing_id = self._source_to_incident.get(alert.source_id)
        if existing_id:
            incident = self._find_incident(existing_id)
            return ProcessResult(
                action="DUPLICATE",
                incident=incident,
                score=100,
                reasons=["source_id 已处理，忽略重复投递"],
                duplicate_of=existing_id,
            )

        alert.fingerprint = make_fingerprint(alert)
        candidates: list[tuple[int, Incident, list[str]]] = []

        for incident in self.incidents:
            # Resolved incidents are historical records, not merge candidates.
            if incident.status != "ACTIVE":
                continue
            delta = abs(alert.starts_at - incident.last_seen_at)
            if delta > timedelta(seconds=self.window_seconds):
                continue
            score, reasons = self._score(alert, incident, delta)
            if score > 0:
                candidates.append((score, incident, reasons))

        if candidates:
            best_score = max(item[0] for item in candidates)
            best = [item for item in candidates if item[0] == best_score]
            if best_score >= self.threshold and len(best) > 1:
                incident = self._new_incident(alert)
                return ProcessResult(
                    action="AMBIGUOUS",
                    incident=incident,
                    score=best_score,
                    reasons=["多个候选事件最高分并列，已创建独立事件，等待人工确认"],
                )
            if best_score >= self.threshold:
                _, incident, reasons = best[0]
                incident.alerts.append(alert)
                incident.last_seen_at = max(incident.last_seen_at, alert.starts_at)
                self._source_to_incident[alert.source_id] = incident.incident_id
                return ProcessResult("JOINED", incident, best_score, reasons)

        incident = self._new_incident(alert)
        return ProcessResult(
            action="CREATED",
            incident=incident,
            score=0,
            reasons=["没有候选事件达到关联阈值，创建新事件"],
        )

    def resolve(self, source_id: str, resolved_at: datetime) -> dict[str, object]:
        """Resolve one alert instance; close its incident only when all alerts resolve."""
        if resolved_at.tzinfo is None or resolved_at.utcoffset() is None:
            raise ValueError("resolved_at must be timezone-aware")
        incident_id = self._source_to_incident.get(source_id)
        if incident_id is None:
            raise KeyError(f"unknown source_id: {source_id}")

        incident = self._find_incident(incident_id)
        if source_id in self._resolved_sources:
            return {
                "changed": False,
                "incident_id": incident_id,
                "incident_status": incident.status,
                "resolved_alerts": sum(
                    alert.source_id in self._resolved_sources
                    for alert in incident.alerts
                ),
                "alert_count": len(incident.alerts),
            }

        self._resolved_sources.add(source_id)
        resolved_count = sum(
            alert.source_id in self._resolved_sources
            for alert in incident.alerts
        )
        if resolved_count == len(incident.alerts):
            incident.status = "RESOLVED"
            incident.resolved_at = resolved_at
        return {
            "changed": True,
            "incident_id": incident_id,
            "incident_status": incident.status,
            "resolved_alerts": resolved_count,
            "alert_count": len(incident.alerts),
        }

    def _new_incident(self, alert: Alert) -> Incident:
        self._counter += 1
        incident = Incident(
            incident_id=f"INC-{self._counter:06d}",
            created_at=alert.starts_at,
            last_seen_at=alert.starts_at,
            alerts=[alert],
        )
        self.incidents.append(incident)
        self._source_to_incident[alert.source_id] = incident.incident_id
        return incident

    def _find_incident(self, incident_id: str) -> Incident:
        for incident in self.incidents:
            if incident.incident_id == incident_id:
                return incident
        raise RuntimeError(f"incident not found: {incident_id}")

    @staticmethod
    def _score(
        alert: Alert,
        incident: Incident,
        delta: timedelta,
    ) -> tuple[int, list[str]]:
        score = 0
        reasons: list[str] = []
        previous = incident.alerts

        if any(item.app_id == alert.app_id for item in previous):
            score += 35
            reasons.append("同一应用")
        if any(item.resource == alert.resource for item in previous):
            score += 30
            reasons.append("同一资源")
        if any(item.fingerprint == alert.fingerprint for item in previous):
            score += 25
            reasons.append("告警指纹相同")
        if delta <= timedelta(minutes=2):
            score += 10
            reasons.append("时间间隔不超过 2 分钟")
        elif delta <= timedelta(seconds=600):
            score += 5
            reasons.append("时间间隔处于关联窗口内")
        return min(score, 100), reasons

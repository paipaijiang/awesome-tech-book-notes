"""Stable alert fingerprint helpers."""

import hashlib
import json

from .models import Alert

# These labels often change between samples and should not split one alert family.
DEFAULT_IGNORED_LABELS = {
    "instance",
    "pod",
    "container_id",
    "endpoint",
    "timestamp",
}


def make_fingerprint(
    alert: Alert,
    ignored_labels: set[str] | None = None,
) -> str:
    """Build a deterministic fingerprint from stable alert identity fields.

    Resource identity is deliberately not included: callers may use a separate
    resource-level key when they need to distinguish per-instance incidents.
    """
    ignored = DEFAULT_IGNORED_LABELS if ignored_labels is None else ignored_labels
    stable_labels = {
        key: value
        for key, value in alert.labels.items()
        if key not in ignored
    }
    payload = {
        "app_id": alert.app_id.strip().lower(),
        "alert_name": alert.alert_name.strip().lower(),
        "labels": stable_labels,
    }
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

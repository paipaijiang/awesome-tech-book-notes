import unittest
from datetime import datetime, timedelta, timezone

from alert_correlation import Alert, CorrelationEngine
from alert_correlation.fingerprint import make_fingerprint


BASE = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)


def make_alert(
    source_id: str,
    *,
    app_id: str = "order-api",
    resource: str = "pod/order-1",
    alert_name: str = "CPU_HIGH",
    minute: float = 0,
    labels: dict[str, str] | None = None,
) -> Alert:
    return Alert(
        source_id=source_id,
        app_id=app_id,
        resource=resource,
        alert_name=alert_name,
        starts_at=BASE + timedelta(minutes=minute),
        labels=labels or {"severity": "critical", "instance": "10.0.0.1"},
    )


class FingerprintTests(unittest.TestCase):
    def test_volatile_label_does_not_change_fingerprint(self):
        first = make_alert("a-1", labels={"severity": "critical", "instance": "10.0.0.1"})
        second = make_alert("a-2", labels={"instance": "10.0.0.2", "severity": "critical"})
        self.assertEqual(make_fingerprint(first), make_fingerprint(second))

    def test_stable_label_changes_fingerprint(self):
        first = make_alert("a-1", labels={"severity": "critical"})
        second = make_alert("a-2", labels={"severity": "warning"})
        self.assertNotEqual(make_fingerprint(first), make_fingerprint(second))


class EngineTests(unittest.TestCase):
    def test_first_alert_creates_incident(self):
        result = CorrelationEngine().process(make_alert("source-1"))
        self.assertEqual(result.action, "CREATED")
        self.assertEqual(len(result.incident.alerts), 1)

    def test_same_source_id_is_idempotent(self):
        engine = CorrelationEngine()
        first = engine.process(make_alert("source-1"))
        second = engine.process(make_alert("source-1"))
        self.assertEqual(second.action, "DUPLICATE")
        self.assertEqual(first.incident.incident_id, second.incident.incident_id)
        self.assertEqual(len(first.incident.alerts), 1)

    def test_same_app_close_alerts_join(self):
        engine = CorrelationEngine(threshold=45)
        first = engine.process(make_alert("source-1"))
        second = engine.process(make_alert("source-2", minute=1))
        self.assertEqual(second.action, "JOINED")
        self.assertEqual(first.incident.incident_id, second.incident.incident_id)

    def test_alert_outside_window_creates_new_incident(self):
        engine = CorrelationEngine(window_seconds=300)
        first = engine.process(make_alert("source-1"))
        second = engine.process(make_alert("source-2", minute=10))
        self.assertEqual(second.action, "CREATED")
        self.assertNotEqual(first.incident.incident_id, second.incident.incident_id)

    def test_equal_best_candidates_are_marked_ambiguous(self):
        engine = CorrelationEngine(window_seconds=600, threshold=65)
        first = engine.process(make_alert("source-1", minute=0, resource="pod/a"))
        second = engine.process(make_alert("source-2", minute=11, resource="pod/b"))
        self.assertEqual(second.action, "CREATED")
        result = engine.process(make_alert("source-3", minute=5.5, resource="pod/c"))
        self.assertEqual(result.action, "AMBIGUOUS")
        self.assertNotIn(result.incident.incident_id, {
            first.incident.incident_id, second.incident.incident_id
        })
        self.assertEqual(len(engine.incidents), 3)

    def test_incident_closes_only_after_all_alerts_resolve(self):
        engine = CorrelationEngine(threshold=45)
        first = engine.process(make_alert("source-1"))
        second = engine.process(make_alert("source-2", minute=1))
        self.assertEqual(first.incident.incident_id, second.incident.incident_id)

        partial = engine.resolve("source-1", BASE + timedelta(minutes=2))
        self.assertEqual(partial["incident_status"], "ACTIVE")
        self.assertEqual(partial["resolved_alerts"], 1)

        complete = engine.resolve("source-2", BASE + timedelta(minutes=3))
        self.assertEqual(complete["incident_status"], "RESOLVED")
        self.assertEqual(complete["resolved_alerts"], 2)
        self.assertIsNotNone(first.incident.resolved_at)

    def test_resolved_incident_is_not_reused(self):
        engine = CorrelationEngine(threshold=45)
        first = engine.process(make_alert("source-1"))
        engine.resolve("source-1", BASE + timedelta(minutes=1))
        later = engine.process(make_alert("source-2", minute=2))
        self.assertEqual(later.action, "CREATED")
        self.assertNotEqual(first.incident.incident_id, later.incident.incident_id)

    def test_resolution_is_idempotent_and_unknown_source_rejected(self):
        engine = CorrelationEngine()
        engine.process(make_alert("source-1"))
        at = BASE + timedelta(minutes=1)
        self.assertTrue(engine.resolve("source-1", at)["changed"])
        self.assertFalse(engine.resolve("source-1", at)["changed"])
        with self.assertRaises(KeyError):
            engine.resolve("missing", at)

    def test_naive_datetime_is_rejected(self):
        with self.assertRaises(ValueError):
            Alert(
                source_id="bad",
                app_id="order-api",
                resource="pod/1",
                alert_name="CPU_HIGH",
                starts_at=datetime(2026, 12, 19, 10, 0),
            )


if __name__ == "__main__":
    unittest.main()

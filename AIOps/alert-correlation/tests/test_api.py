import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from alert_correlation.app import create_app


class AlertApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "alerts.db"
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def payload(self, source_id="src-001", minute=0):
        starts_at = datetime(2026, 12, 19, 10, minute, tzinfo=timezone.utc)
        return {
            "source_id": source_id,
            "app_id": "order-api",
            "resource": "pod/order-1",
            "alert_name": "CPU_HIGH",
            "starts_at": starts_at.isoformat(),
            "labels": {"severity": "critical"},
        }

    def resolve(self, source_id="src-001", minute=2):
        return self.client.post(
            f"/alerts/{source_id}/resolve",
            json={"resolved_at": datetime(2026, 12, 19, 10, minute, tzinfo=timezone.utc).isoformat()},
        )

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_receive_and_query_incident(self):
        response = self.client.post("/alerts", json=self.payload())
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["action"], "CREATED")
        incident_id = response.json()["incident_id"]
        detail = self.client.get(f"/incidents/{incident_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["alert_count"], 1)
        self.assertEqual(detail.json()["status"], "ACTIVE")

    def test_duplicate_source_id_is_idempotent(self):
        first = self.client.post("/alerts", json=self.payload())
        second = self.client.post("/alerts", json=self.payload())
        self.assertEqual(first.json()["action"], "CREATED")
        self.assertEqual(second.json()["action"], "DUPLICATE")
        self.assertEqual(first.json()["incident_id"], second.json()["incident_id"])

    def test_resolution_closes_incident_and_is_idempotent(self):
        created = self.client.post("/alerts", json=self.payload())
        incident_id = created.json()["incident_id"]
        first = self.resolve()
        second = self.resolve()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["incident_status"], "RESOLVED")
        self.assertTrue(first.json()["changed"])
        self.assertFalse(second.json()["changed"])
        detail = self.client.get(f"/incidents/{incident_id}").json()
        self.assertEqual(detail["status"], "RESOLVED")
        self.assertIsNotNone(detail["resolved_at"])
        self.assertEqual(self.client.get("/incidents?status=RESOLVED").json()["total"], 1)

    def test_unknown_source_cannot_resolve(self):
        response = self.resolve("missing-source")
        self.assertEqual(response.status_code, 404)

    def test_resolution_state_survives_restart(self):
        created = self.client.post("/alerts", json=self.payload())
        incident_id = created.json()["incident_id"]
        self.resolve()

        self.client.__exit__(None, None, None)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)
        self.client.__enter__()

        detail = self.client.get(f"/incidents/{incident_id}").json()
        self.assertEqual(detail["status"], "RESOLVED")
        self.assertEqual(detail["alert_count"], 1)

    def test_failed_persistence_does_not_publish_engine_state(self):
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("ALTER TABLE accepted_alerts RENAME TO accepted_alerts_broken")
        failed = self.client.post("/alerts", json=self.payload("src-fail"))
        self.assertEqual(failed.status_code, 503)
        self.assertEqual(self.client.get("/incidents").json()["total"], 0)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("ALTER TABLE accepted_alerts_broken RENAME TO accepted_alerts")
        retried = self.client.post("/alerts", json=self.payload("src-fail"))
        self.assertEqual(retried.status_code, 202)
        self.assertEqual(retried.json()["action"], "CREATED")
        self.assertEqual(self.client.get("/incidents").json()["total"], 1)

    def test_incident_limit_is_bounded(self):
        self.assertEqual(self.client.get("/incidents?limit=0").status_code, 422)
        self.assertEqual(self.client.get("/incidents?limit=201").status_code, 422)

    def test_naive_timestamp_is_rejected(self):
        payload = self.payload()
        payload["starts_at"] = "2026-12-19T10:00:00"
        self.assertEqual(self.client.post("/alerts", json=payload).status_code, 422)

    def test_naive_resolved_timestamp_is_rejected(self):
        response = self.client.post(
            "/alerts/src-001/resolve",
            json={"resolved_at": "2026-12-19T10:02:00"},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

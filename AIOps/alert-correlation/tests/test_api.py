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

    def test_duplicate_source_id_is_idempotent(self):
        first = self.client.post("/alerts", json=self.payload())
        second = self.client.post("/alerts", json=self.payload())
        self.assertEqual(first.json()["action"], "CREATED")
        self.assertEqual(second.json()["action"], "DUPLICATE")
        self.assertEqual(first.json()["incident_id"], second.json()["incident_id"])

    def test_state_is_restored_after_restart(self):
        first = self.client.post("/alerts", json=self.payload())
        incident_id = first.json()["incident_id"]

        self.client.__exit__(None, None, None)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)
        self.client.__enter__()

        detail = self.client.get(f"/incidents/{incident_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["alert_count"], 1)

    def test_naive_timestamp_is_rejected(self):
        payload = self.payload()
        payload["starts_at"] = "2026-12-19T10:00:00"
        response = self.client.post("/alerts", json=payload)
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

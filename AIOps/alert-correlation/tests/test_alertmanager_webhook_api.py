"""End-to-end tests for the native Alertmanager webhook endpoint."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from alert_correlation.app import create_app


class AlertmanagerWebhookApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "alerts.db"
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def alert(self, status="firing", fingerprint="fp-001", minute=0):
        return {
            "status": status,
            "labels": {
                "alertname": "HighCPU",
                "appid": "order-api",
                "instance": "10.0.0.8:9100",
                "severity": "critical",
            },
            "startsAt": f"2026-12-27T10:{minute:02d}:00Z",
            "endsAt": "0001-01-01T00:00:00Z",
            "fingerprint": fingerprint,
        }

    def webhook(self, alerts):
        return self.client.post(
            "/webhooks/alertmanager",
            json={"receiver": "ops", "status": "firing", "version": "4", "alerts": alerts},
        )

    def restart(self):
        self.client.__exit__(None, None, None)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)
        self.client.__enter__()

    def test_firing_creates_and_persists_incident(self):
        response = self.webhook([self.alert()])
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["accepted"], 1)
        self.assertEqual(self.client.get("/incidents").json()["total"], 1)

    def test_resolved_closes_incident(self):
        self.assertEqual(self.webhook([self.alert()]).json()["accepted"], 1)
        resolved = self.webhook([self.alert(status="resolved")])
        self.assertEqual(resolved.status_code, 202)
        self.assertEqual(resolved.json()["resolved"], 1)
        self.assertEqual(self.client.get("/incidents?status=RESOLVED").json()["total"], 1)

    def test_unknown_resolution_does_not_discard_firing(self):
        response = self.webhook([
            self.alert(fingerprint="fp-good"),
            self.alert(status="resolved", fingerprint="unknown"),
        ])
        self.assertEqual(response.status_code, 202)
        body = response.json()
        self.assertEqual(body["accepted"], 1)
        self.assertEqual(body["resolved"], 0)
        self.assertEqual(len(body["errors"]), 1)
        self.assertEqual(self.client.get("/incidents").json()["total"], 1)

    def test_duplicate_webhook_is_idempotent(self):
        first = self.webhook([self.alert()])
        second = self.webhook([self.alert()])
        self.assertEqual(first.json()["accepted"], 1)
        self.assertEqual(second.json()["accepted"], 0)
        self.assertEqual(second.json()["duplicates"], 1)
        self.assertEqual(self.client.get("/incidents").json()["total"], 1)

    def test_resolved_state_survives_restart(self):
        self.webhook([self.alert()])
        self.webhook([self.alert(status="resolved")])
        self.restart()
        self.assertEqual(self.client.get("/incidents?status=RESOLVED").json()["total"], 1)

    def test_invalid_item_does_not_discard_valid_item(self):
        bad = self.alert()
        bad["labels"] = {"alertname": "HighCPU"}
        response = self.webhook([bad, self.alert(fingerprint="fp-valid")])
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["accepted"], 1)
        self.assertEqual(len(response.json()["errors"]), 1)

    def test_malformed_webhook_body_returns_422(self):
        response = self.client.post("/webhooks/alertmanager", json={"status": "firing"})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

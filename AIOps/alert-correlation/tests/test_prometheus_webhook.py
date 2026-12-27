"""Tests for the Alertmanager webhook adapter."""
import unittest

from alert_correlation.prometheus_webhook import parse_alertmanager_webhook


class PrometheusWebhookTests(unittest.TestCase):
    def test_maps_firing_alert(self):
        batch = parse_alertmanager_webhook({
            "receiver": "ops",
            "status": "firing",
            "alerts": [{
                "status": "firing",
                "labels": {
                    "alertname": "HighCPU",
                    "appid": "order-api",
                    "instance": "10.0.0.8:9100",
                    "severity": "critical",
                },
                "startsAt": "2026-12-27T10:00:00Z",
                "fingerprint": "abc123",
            }],
        })
        self.assertEqual(len(batch.alerts), 1)
        alert = batch.alerts[0]
        self.assertEqual(alert.app_id, "order-api")
        self.assertEqual(alert.resource, "10.0.0.8:9100")
        self.assertEqual(alert.alert_name, "HighCPU")
        self.assertEqual(alert.source_id, "prometheus:abc123:2026-12-27T10:00:00+00:00")
        self.assertEqual(alert.labels["severity"], "critical")
        self.assertEqual(batch.errors, [])

    def test_resolved_notification_returns_same_source_id(self):
        common = {
            "labels": {
                "alertname": "HighCPU",
                "appid": "order-api",
                "instance": "10.0.0.8:9100",
            },
            "startsAt": "2026-12-27T10:00:00Z",
            "fingerprint": "abc123",
        }
        firing = parse_alertmanager_webhook({"alerts": [{**common, "status": "firing"}]})
        resolved = parse_alertmanager_webhook({"alerts": [{**common, "status": "resolved"}]})
        self.assertEqual(
            firing.alerts[0].source_id,
            resolved.resolved_source_ids[0],
        )

    def test_keeps_good_alert_when_another_item_is_invalid(self):
        batch = parse_alertmanager_webhook({
            "alerts": [
                {"status": "firing", "labels": {}, "startsAt": "2026-12-27T10:00:00Z"},
                {
                    "status": "firing",
                    "labels": {
                        "alertname": "HighCPU",
                        "app_id": "order-api",
                        "pod": "order-api-7d9",
                    },
                    "startsAt": "2026-12-27T10:00:00Z",
                },
            ],
        })
        self.assertEqual(len(batch.alerts), 1)
        self.assertEqual(len(batch.errors), 1)

    def test_requires_timezone(self):
        batch = parse_alertmanager_webhook({
            "alerts": [{
                "status": "firing",
                "labels": {
                    "alertname": "HighCPU",
                    "service": "order-api",
                    "instance": "10.0.0.8",
                },
                "startsAt": "2026-12-27T10:00:00",
            }],
        })
        self.assertEqual(batch.alerts, [])
        self.assertIn("timezone", batch.errors[0])

    def test_requires_alerts_array(self):
        with self.assertRaises(ValueError):
            parse_alertmanager_webhook({"status": "firing"})


if __name__ == "__main__":
    unittest.main()

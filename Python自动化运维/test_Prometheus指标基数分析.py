import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from Prometheus指标基数分析 import ParseError, analyze, parse_labels

HERE = Path(__file__).resolve().parent


class LabelParserTests(unittest.TestCase):
    def test_commas_and_escaped_characters(self):
        labels = parse_labels(r'job="api",path="/v1,a",note="line\nquote\"ok\""', 1)
        self.assertEqual(labels["path"], "/v1,a")
        self.assertEqual(labels["note"], 'line\nquote"ok"')

    def test_duplicate_label_rejected(self):
        with self.assertRaises(ParseError):
            parse_labels('zone="a",zone="b"', 1)

    def test_trailing_comma_rejected(self):
        with self.assertRaises(ParseError):
            parse_labels('job="api",', 1)

    def test_empty_label_set(self):
        self.assertEqual(parse_labels("", 1), {})


class AnalyzeTests(unittest.TestCase):
    def test_counts_unique_series_and_label_values(self):
        text = (
            "# HELP http_requests_total Total requests\n"
            "# TYPE http_requests_total counter\n"
            'http_requests_total{method="GET",status="200"} 10\n'
            'http_requests_total{method="GET",status="200"} 11\n'
            'http_requests_total{method="POST",status="500"} 2 1730000000\n'
            "process_cpu_seconds_total 4.2\n"
        )
        result = analyze(io.StringIO(text))
        self.assertEqual(result["sample_lines"], 4)
        self.assertEqual(result["metric_count"], 2)
        self.assertEqual(result["unique_series"], 3)
        self.assertEqual(result["labels"], [
            {"name": "method", "values": 2},
            {"name": "status", "values": 2},
        ])
        self.assertEqual(result["metric_labels"], [
            {
                "metric": "http_requests_total",
                "labels": [
                    {"name": "method", "values": 2},
                    {"name": "status", "values": 2},
                ],
            }
        ])

    def test_malformed_sample_is_not_silently_ignored(self):
        with self.assertRaises(ParseError):
            analyze(io.StringIO("this is not a sample\n"))


class CliTests(unittest.TestCase):
    def test_json_from_stdin(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "Prometheus指标基数分析.py"), "--json"],
            input='demo_metric{service="checkout"} 1\n',
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["unique_series"], 1)
        self.assertEqual(payload["labels"][0]["name"], "service")

    def test_top_must_be_positive(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "Prometheus指标基数分析.py"), "--top", "0"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--top must be >= 1", result.stderr)


if __name__ == "__main__":
    unittest.main()

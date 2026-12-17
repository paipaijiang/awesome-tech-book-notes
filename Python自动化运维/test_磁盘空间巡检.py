import unittest
from unittest.mock import patch
from collections import namedtuple

from 磁盘空间巡检 import check_path


Usage = namedtuple("Usage", "total used free")


class DiskCheckTests(unittest.TestCase):
    @patch("磁盘空间巡检.shutil.disk_usage", return_value=Usage(1000, 900, 100))
    def test_returns_warning_when_threshold_reached(self, mocked_usage):
        result = check_path(".", threshold=90)
        self.assertEqual(result["status"], "WARNING")
        self.assertEqual(result["used_percent"], 90.0)

    @patch("磁盘空间巡检.shutil.disk_usage", return_value=Usage(1000, 500, 500))
    def test_returns_ok_below_threshold(self, mocked_usage):
        result = check_path(".", threshold=85)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["used_percent"], 50.0)

    def test_rejects_invalid_threshold(self):
        with self.assertRaises(ValueError):
            check_path(".", threshold=0)

    def test_rejects_missing_path(self):
        with self.assertRaises(FileNotFoundError):
            check_path("./this-directory-should-not-exist-987654")


if __name__ == "__main__":
    unittest.main()

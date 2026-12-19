import contextlib
import io
import math
import unittest

from SLO错误预算燃烧率计算 import (
    calculate,
    calculate_budget_consumption_pct,
    calculate_burn_rate,
    main,
)


class BurnRateTests(unittest.TestCase):
    def test_at_slo_boundary_burn_rate_is_one(self):
        error_ratio, allowed_ratio, burn_rate = calculate_burn_rate(1, 1000, 0.999)
        self.assertAlmostEqual(error_ratio, 0.001)
        self.assertAlmostEqual(allowed_ratio, 0.001)
        self.assertAlmostEqual(burn_rate, 1.0)

    def test_twice_allowed_error_rate_burns_at_two_x(self):
        _, _, burn_rate = calculate_burn_rate(2, 1000, 0.999)
        self.assertAlmostEqual(burn_rate, 2.0)

    def test_budget_consumption_uses_period_length(self):
        # 1x burn for 24 hours in a 30-day period consumes 1/30 of budget.
        pct = calculate_budget_consumption_pct(1, 24, 30)
        self.assertAlmostEqual(pct, 100 / 30)

    def test_calculate_returns_complete_result(self):
        result = calculate(10, 10000, 0.999, 1, 30)
        self.assertAlmostEqual(result.error_ratio, 0.001)
        self.assertAlmostEqual(result.burn_rate, 1.0)
        self.assertAlmostEqual(result.budget_consumption_pct, 100 / 720)

    def test_rejects_zero_total(self):
        with self.assertRaisesRegex(ValueError, "total_count"):
            calculate_burn_rate(0, 0, 0.999)

    def test_rejects_invalid_error_counts(self):
        for errors, total in ((-1, 10), (11, 10)):
            with self.subTest(errors=errors, total=total):
                with self.assertRaises(ValueError):
                    calculate_burn_rate(errors, total, 0.999)

    def test_rejects_invalid_slo(self):
        for slo in (0, 1, -0.1, 1.1):
            with self.subTest(slo=slo):
                with self.assertRaises(ValueError):
                    calculate_burn_rate(1, 10, slo)

    def test_rejects_invalid_window_or_period(self):
        for window, period in ((0, 30), (-1, 30), (1, 0)):
            with self.subTest(window=window, period=period):
                with self.assertRaises(ValueError):
                    calculate_budget_consumption_pct(1, window, period)

    def test_rejects_non_finite_window_values(self):
        for window, period in ((math.inf, 30), (1, math.nan)):
            with self.subTest(window=window, period=period):
                with self.assertRaises(ValueError):
                    calculate_budget_consumption_pct(1, window, period)

    def test_cli_text_output(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main([
                "--total", "1000", "--errors", "2", "--slo", "0.999",
                "--window-hours", "1",
            ])
        self.assertEqual(code, 0)
        self.assertIn("错误预算燃烧率: 2.00x", output.getvalue())

    def test_cli_rejects_bad_input(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main([
                "--total", "0", "--errors", "0", "--slo", "0.999",
                "--window-hours", "1",
            ])
        self.assertEqual(code, 2)
        self.assertIn("total_count", errors.getvalue())


if __name__ == "__main__":
    unittest.main()

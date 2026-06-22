import unittest
from datetime import date

from etl_framework.dates import resolve_date_window


class DateWindowTest(unittest.TestCase):
    def test_month_to_date(self):
        self.assertEqual(
            resolve_date_window("month_to_date", date(2026, 6, 21)),
            (date(2026, 6, 1), date(2026, 6, 21)),
        )

    def test_single_date(self):
        self.assertEqual(
            resolve_date_window("single_date", date(2026, 6, 21)),
            (date(2026, 6, 21), date(2026, 6, 21)),
        )


if __name__ == "__main__":
    unittest.main()

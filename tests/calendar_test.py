"""Календарь: сетка месяца и листание. Окно не открывается, GTK не нужен."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "popups"))
import calendar_popup as popup  # noqa: E402

class Grid(unittest.TestCase):
    def test_always_six_weeks_so_the_card_never_jumps(self):
        for year in (2026, 2027, 2028):
            for month in range(1, 13):
                with self.subTest(f"{year}-{month}"):
                    weeks = popup.weeks(year, month)
                    self.assertEqual([len(w) for w in weeks], [7] * 6)

    def test_weeks_start_on_monday_and_days_are_consecutive(self):
        days = [d for w in popup.weeks(2026, 12) for d in w]
        self.assertEqual(days[0], date(2026, 11, 30))
        self.assertEqual({(b - a).days for a, b in zip(days, days[1:])}, {1})

    def test_whole_month_is_there(self):
        days = {d for w in popup.weeks(2028, 2) for d in w}
        self.assertTrue({date(2028, 2, n) for n in range(1, 30)} <= days)

class Shift(unittest.TestCase):
    def test_next_and_previous_cross_the_year(self):
        self.assertEqual(popup.shift(2026, 12, 1), (2027, 1))
        self.assertEqual(popup.shift(2026, 1, -1), (2025, 12))

    def test_by_a_year(self):
        self.assertEqual(popup.shift(2026, 5, 12), (2027, 5))

    def test_stops_at_the_edges_of_the_calendar(self):
        self.assertEqual(popup.shift(1, 1, -1), (1, 1))
        self.assertEqual(popup.shift(9999, 12, 1), (9999, 12))

class Words(unittest.TestCase):
    def test_date_line(self):
        self.assertEqual(popup.long_date(date(2026, 12, 16)), "Среда, 16 декабря")

    def test_month_title(self):
        self.assertEqual(popup.month_title(2026, 5), "Май 2026")

if __name__ == "__main__":
    unittest.main()

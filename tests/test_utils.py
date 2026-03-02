import unittest

from app.utils import normalize_iso_date, parse_date, safe_float, safe_int


class UtilsTestCase(unittest.TestCase):
    def test_parse_date_supported_formats(self) -> None:
        self.assertEqual(parse_date("2024-03-22").isoformat(), "2024-03-22")
        self.assertEqual(parse_date("22 March 2024").isoformat(), "2024-03-22")
        self.assertEqual(parse_date("22 Mar 2024").isoformat(), "2024-03-22")

    def test_normalize_iso_date_invalid(self) -> None:
        self.assertIsNone(normalize_iso_date("not-a-date"))

    def test_safe_cast_helpers(self) -> None:
        self.assertEqual(safe_int("5"), 5)
        self.assertEqual(safe_int("5.8"), 5)
        self.assertEqual(safe_int(None, default=9), 9)
        self.assertEqual(safe_float("2.5"), 2.5)
        self.assertIsNone(safe_float("bad"))


if __name__ == "__main__":
    unittest.main()

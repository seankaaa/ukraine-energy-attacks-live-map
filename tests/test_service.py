import unittest

from app.service import _apply_filters, _summary


def _events():
    return [
        {
            "event_id": "1",
            "event_date": "2022-10-10",
            "admin1": "Kyiv",
            "location": "Kyiv",
            "event_type": "Explosions/Remote violence",
            "sub_event_type": "Air/drone strike",
            "actor1": "A",
            "actor2": "B",
            "notes": "power grid",
            "tags": "energy",
            "fatalities": 1,
        },
        {
            "event_id": "2",
            "event_date": "2024-03-22",
            "admin1": "Kharkiv",
            "location": "Kharkiv",
            "event_type": "Explosions/Remote violence",
            "sub_event_type": "Air/drone strike",
            "actor1": "A",
            "actor2": "B",
            "notes": "thermal power plant",
            "tags": "energy",
            "fatalities": 0,
        },
    ]


class ServiceTestCase(unittest.TestCase):
    def test_apply_filters_date_and_region(self) -> None:
        events = _events()
        filtered = _apply_filters(
            events,
            start_date="2024-01-01",
            end_date="2024-12-31",
            admin1="Kharkiv",
            text=None,
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["event_id"], "2")

    def test_summary_basic(self) -> None:
        events = _events()
        summary = _summary(events)
        self.assertEqual(summary["total_events"], 2)
        self.assertEqual(summary["total_fatalities"], 1)
        self.assertEqual(summary["first_event"], "2022-10-10")
        self.assertEqual(summary["last_event"], "2024-03-22")


if __name__ == "__main__":
    unittest.main()

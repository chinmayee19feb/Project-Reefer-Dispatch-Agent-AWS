"""Old or unreadable telemetry must never be presented as safe."""
import os, sys, unittest
from datetime import datetime
from pathlib import Path

os.environ["DEMO_MODE"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.agent_tools import STALE_AFTER_MIN, _data_status, query_telemetry_database

NOW = datetime(2026, 12, 22, 15, 0)


class Freshness(unittest.TestCase):
    def test_recent_reading_is_current(self):
        self.assertEqual(_data_status("2026-12-22 14:45", NOW), "current")

    def test_old_reading_is_unknown(self):
        self.assertEqual(_data_status("2026-12-22 14:29", NOW), "UNKNOWN (31 min old)")

    def test_unreadable_time_is_unknown(self):
        self.assertTrue(_data_status(None, NOW).startswith("UNKNOWN"))

    def test_tool_marks_every_row(self):
        out = query_telemetry_database.invoke("SELECT TOP 2 event_time, temperature_c FROM FDE_views.vw_active_fleet")
        self.assertIn("data_status", out.splitlines()[0])

    def test_query_without_event_time_is_not_presented_as_current(self):
        out = query_telemetry_database.invoke("SELECT TOP 2 temperature_c FROM FDE_views.vw_active_fleet")
        self.assertIn("freshness not checked", out)


if __name__ == "__main__":
    unittest.main()

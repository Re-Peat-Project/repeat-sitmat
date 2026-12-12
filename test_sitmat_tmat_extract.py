import csv
from argparse import Namespace
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from sitmat_tmat_extract import run_process, save_gz


class ConcessionHistoryTest(TestCase):
    def test_refresh_keeps_history_gaps_after_rolling_window_moves(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            snapshots = out / "raw" / "concession"
            save_gz(snapshots / "2026-10-30.json.gz", {"features": [{"properties": {
                "id": "station",
                "detail": {"Tanggal": "2026-10-30", "WaterLevel": -30},
                "history": [
                    {"tanggal": "2026-10-03", "water_level": -45},
                    {"tanggal": "2026-10-29", "water_level": -29},
                ],
            }}]})
            save_gz(snapshots / "2026-11-23.json.gz", {"features": [{"properties": {
                "id": "station",
                "detail": {"Tanggal": "2026-11-23", "WaterLevel": -23},
                "history": [
                    {"tanggal": "2026-10-29", "water_level": -31},
                    {"tanggal": "2026-10-30", "water_level": -60},
                    {"tanggal": "2026-11-22", "water_level": -22},
                ],
            }}]})
            args = Namespace(start_d=date(2026, 10, 1), end_d=date(2026, 11, 23),
                             min_wl=-500, max_wl=100, spike_cm=60)
            self.assertEqual(run_process(args, out), 0)
            with (out / "processed" / "daily_long.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 5)
            by_day = {row["date"]: (float(row["water_level_cm"]), row["source"]) for row in rows}
            self.assertEqual(by_day["2026-10-03"], (-45, "history"))
            self.assertEqual(by_day["2026-10-29"], (-31, "history"))
            self.assertEqual(by_day["2026-10-30"], (-30, "snapshot"))

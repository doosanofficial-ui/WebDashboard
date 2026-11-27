import csv
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_instrument_recording_export import verify


SESSION = "7C599EFB-86E0-4FFD-83E3-46A0FCBA3552"
HEADER = ("sequence", "session_id", "kind", "source_timestamp", "received_at",
          "received_monotonic", "payload_json")


class InstrumentExportTests(unittest.TestCase):
    def fixture(self, directory, wrong_value=False):
        root = Path(directory)
        database, exported = root / "measurements.sqlite3", root / "recording.csv"
        rows = []

        def add(kind, time, monotonic, payload):
            rows.append((len(rows) + 1, SESSION, kind, time, time, monotonic, json.dumps(payload)))

        for seq, payload, values in [
            (1, [232, 3, 88, 2, 152, 8], [100.0, 60.0, 2200]),
            (2, [237, 3, 91, 2, 183, 8], [100.5, 60.3, 2231]),
        ]:
            epoch, monotonic = 100 + seq, seq * 100000000
            add("CAN", epoch, monotonic, {"sequence": seq, "dlc": 6, "canID": 0x123, "isExtended": False,
                "sourceAdapter": "demo", "sourceTransport": "mock", "payload": payload,
                "receivedAtEpoch": epoch, "receivedAtMonotonicNanos": monotonic})
            for index, (name, unit, raw) in enumerate(zip(
                ("demo.signal", "demo.speed", "demo.rpm"), ("demo", "km/h", "rpm"),
                ([1000, 600, 2200] if seq == 1 else [1005, 603, 2231]),
            )):
                add("SIGNAL", epoch, monotonic, {"frameSequence": seq, "signalID": name,
                    "source": "demo", "unit": unit, "rawValue": raw,
                    "value": (1 if wrong_value and index == 2 else values[index]),
                    "receivedAtEpoch": epoch, "receivedAtMonotonicNanos": monotonic})
        add("SYSTEM", 103, 300000000, {"name": "MARK"})
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE measurement_sessions (session_id TEXT, started_at REAL, ended_at REAL, mode TEXT)")
            db.execute("INSERT INTO measurement_sessions VALUES (?,100,105,'DEMO')", (SESSION,))
            db.execute("CREATE TABLE measurements (sequence INTEGER, session_id TEXT, kind TEXT, "
                       "source_timestamp REAL, received_at REAL, received_monotonic INTEGER, payload_json TEXT)")
            db.executemany("INSERT INTO measurements VALUES (?,?,?,?,?,?,?)", rows)
        with exported.open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows([HEADER, *rows])
        return database, exported

    def test_matches_new_closed_demo_export_against_raw_words(self):
        with tempfile.TemporaryDirectory() as directory:
            database, exported = self.fixture(directory)
            report = verify(database, exported, SESSION, started_after=99)
            self.assertEqual(report["frames"], 2)
            self.assertEqual(report["marks"], 1)
            self.assertEqual(report["signals"]["demo.rpm"]["max"], 2231)

    def test_rejects_mistranslated_value_even_if_both_storage_layers_agree(self):
        with tempfile.TemporaryDirectory() as directory:
            database, exported = self.fixture(directory, wrong_value=True)
            with self.assertRaisesRegex(ValueError, "not decoded from its frame"):
                verify(database, exported, SESSION, started_after=99)

    def test_rejects_stale_selection_or_csv_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            database, exported = self.fixture(directory)
            with self.assertRaisesRegex(ValueError, "newly started"):
                verify(database, exported, SESSION, started_after=101)
            with exported.open(encoding="utf-8") as file:
                rows = list(csv.reader(file))
            rows[1][4] = "99"
            with exported.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows(rows)
            with self.assertRaisesRegex(ValueError, "does not match"):
                verify(database, exported, SESSION, started_after=99)

    def test_requires_a_complete_snapshot_without_live_wal_sidecars(self):
        with tempfile.TemporaryDirectory() as directory:
            database, exported = self.fixture(directory)
            database.with_name(database.name + "-wal").write_bytes(b"not a complete snapshot")
            with self.assertRaisesRegex(ValueError, "WAL sidecars"):
                verify(database, exported, SESSION, started_after=99)

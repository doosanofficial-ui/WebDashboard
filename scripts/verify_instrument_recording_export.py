#!/usr/bin/env python3
"""Verify a newly captured synthetic instrument CSV against its copied SQLite DB."""

import argparse
import csv
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path


HEADER = ("sequence", "session_id", "kind", "source_timestamp", "received_at",
          "received_monotonic", "payload_json")
FIELDS = {
    "demo.signal": (0, 0.1, "demo"),
    "demo.speed": (2, 0.1, "km/h"),
    "demo.rpm": (4, 1, "rpm"),
}


def verify(database: Path, exported: Path, session_id: str, started_after: float):
    if not math.isfinite(started_after):
        raise ValueError("Expected a finite start boundary")
    database = database.resolve()
    if any(database.with_name(database.name + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Use a complete, closed SQLite backup without journal or WAL sidecars")
    # A complete backup can retain WAL-mode header flags but has no external journal.
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        metadata = db.execute(
            "SELECT started_at, ended_at, mode FROM measurement_sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if (not metadata or metadata[2] != "DEMO" or metadata[0] < started_after
                or metadata[1] is None or metadata[1] <= metadata[0]):
            raise ValueError("Expected a newly started, closed DEMO session")
        stored = db.execute(
            "SELECT sequence, session_id, kind, source_timestamp, received_at, "
            "received_monotonic, payload_json FROM measurements WHERE session_id = ? ORDER BY sequence",
            (session_id,),
        ).fetchall()
    with exported.open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        if tuple(next(reader, ())) != HEADER:
            raise ValueError("Unexpected CSV header")
        rows = []
        for row in reader:
            if len(row) != len(HEADER):
                raise ValueError("Unexpected CSV column count")
            rows.append((int(row[0]), row[1], row[2], float(row[3]), float(row[4]), int(row[5]), row[6]))
    if not stored or rows != stored:
        raise ValueError("CSV does not match ordered SQLite rows of the selected session")

    frames = {}
    signals = {}
    marks = 0
    for _, _, kind, _, epoch, monotonic, payload in rows:
        event = json.loads(payload)
        if kind == "CAN":
            seq = event["sequence"]
            if (seq in frames or event["sourceAdapter"] != "demo" or event["sourceTransport"] != "mock"
                    or event["isExtended"] or event["canID"] != 0x123
                    or event["dlc"] != 6 or len(event["payload"]) != 6
                    or event["receivedAtEpoch"] != epoch or event["receivedAtMonotonicNanos"] != monotonic):
                raise ValueError("Unexpected synthetic frame identity, provenance, or timestamp")
            frames[seq] = (bytes(event["payload"]), epoch, monotonic)
        elif kind == "SIGNAL":
            key = (event["frameSequence"], event["signalID"])
            if (key in signals or event["source"] != "demo" or event["receivedAtEpoch"] != epoch
                    or event["receivedAtMonotonicNanos"] != monotonic):
                raise ValueError("Unexpected synthetic signal provenance or duplicate")
            signals[key] = event
        elif kind == "SYSTEM":
            marks += event.get("name") == "MARK"
        else:
            raise ValueError("Unexpected kind in the isolated instrument capture")

    if len(frames) < 2 or marks != 1 or len(signals) != len(frames) * len(FIELDS):
        raise ValueError("Expected complete instrument batches, more than one frame, and one MARK")
    values = {key: [] for key in FIELDS}
    for seq, (payload, epoch, monotonic) in frames.items():
        for key, (offset, factor, unit) in FIELDS.items():
            sample = signals.get((seq, key))
            raw = int.from_bytes(payload[offset:offset + 2], "little")
            if (sample is None or sample["unit"] != unit or sample["rawValue"] != raw
                    or not math.isclose(sample["value"], raw * factor, rel_tol=0, abs_tol=1e-9)
                    or sample["receivedAtEpoch"] != epoch or sample["receivedAtMonotonicNanos"] != monotonic):
                raise ValueError(f"{key} not decoded from its frame")
            values[key].append(sample["value"])
    if any(min(values[key]) == max(values[key]) for key in ("demo.speed", "demo.rpm")):
        raise ValueError("Expected changing speed and RPM in the capture")
    return {
        "mode": "DEMO", "session_id": session_id, "frames": len(frames), "rows": len(rows), "marks": marks,
        "signals": {key: {"min": min(samples), "max": max(samples), "unit": FIELDS[key][2]}
                    for key, samples in values.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="Complete SQLite backup without journal sidecars")
    parser.add_argument("exported", type=Path, help="CSV saved from the selected synthetic recording")
    parser.add_argument("--session", required=True)
    parser.add_argument("--started-after", type=float, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.database, args.exported, args.session, args.started_after), indent=2))

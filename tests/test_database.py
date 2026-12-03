"""Unit tests for database initialization and record round trips."""

import sqlite3
from contextlib import closing
import tempfile
from pathlib import Path
import unittest

from database.db import Database
from shared.data_contract import CLASSROOM_IDS


def sample_reading(classroom_id=101):
    return {
        "classroom_id": classroom_id,
        "timestamp": "2026-12-02T09:00:00+00:00",
        "occupancy": 6,
        "capacity": 40,
        "pir_motion": True,
        "co2_ppm": 720,
        "temperature_c": 25.5,
        "energy_kwh": 0.65,
        "devices": {"lights": True, "fans": True, "ac": False},
    }


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "watt_ai.sqlite3"
        self.database = Database(self.path)

    def test_initializes_exactly_two_application_tables_and_seeds_ten_rooms(self):
        with closing(sqlite3.connect(self.path)) as connection:
            names = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                )
            }
        self.assertEqual(names, {"classrooms", "sensor_readings"})
        rooms = self.database.list_classrooms()
        self.assertEqual([room["classroom_id"] for room in rooms], list(CLASSROOM_IDS))
        self.assertTrue(all(room["capacity"] == 40 for room in rooms))

    def test_inserts_and_retrieves_record_in_contract_shape(self):
        reading = sample_reading()
        row_id = self.database.insert_reading(reading)
        self.assertGreater(row_id, 0)
        self.assertEqual(self.database.get_readings(), [reading])
        self.assertEqual(self.database.get_readings(classroom_id=101, limit=1), [reading])

    def test_latest_readings_returns_one_record_per_classroom(self):
        for classroom_id in CLASSROOM_IDS:
            self.database.insert_reading(sample_reading(classroom_id))
        latest = self.database.get_latest_readings()
        self.assertEqual([record["classroom_id"] for record in latest], list(CLASSROOM_IDS))

    def test_rejects_invalid_record_and_unknown_room(self):
        bad = sample_reading()
        bad["occupancy"] = 50
        with self.assertRaisesRegex(ValueError, "occupancy"):
            self.database.insert_reading(bad)

        bad_room = sample_reading()
        bad_room["classroom_id"] = 111
        with self.assertRaisesRegex(ValueError, "101 through 110"):
            self.database.insert_reading(bad_room)

    def test_rejects_invalid_limit(self):
        with self.assertRaisesRegex(ValueError, "limit"):
            self.database.get_readings(limit=-1)


if __name__ == "__main__":
    unittest.main()

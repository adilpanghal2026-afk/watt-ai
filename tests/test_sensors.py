"""Unit tests for the ten-classroom simulator and five-second loop."""

from datetime import datetime, timezone
import tempfile
from pathlib import Path
import unittest

from database.db import Database
from sensors.simulator import SensorSimulator
from shared.data_contract import CLASSROOM_IDS, SENSOR_FIELDS


class FakeStopEvent:
    def __init__(self):
        self.timeouts = []
        self.stopped = False

    def is_set(self):
        return self.stopped

    def wait(self, timeout):
        self.timeouts.append(timeout)
        return self.stopped


class SensorSimulatorTests(unittest.TestCase):
    def setUp(self):
        fixed_time = datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc)
        self.simulator = SensorSimulator(seed=22, clock=lambda: fixed_time)

    def test_generates_one_valid_record_for_each_classroom(self):
        readings = self.simulator.generate_all()
        self.assertEqual([record["classroom_id"] for record in readings], list(CLASSROOM_IDS))
        self.assertTrue(all(set(record) == set(SENSOR_FIELDS) for record in readings))
        self.assertEqual(len({record["timestamp"] for record in readings}), 1)
        self.assertTrue(all(0 <= record["occupancy"] <= record["capacity"] for record in readings))

    def test_rejects_classroom_outside_101_to_110(self):
        with self.assertRaisesRegex(ValueError, "101 through 110"):
            self.simulator.generate_reading(111)

    def test_default_loop_waits_five_seconds_between_saved_cycles(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "test.sqlite3")
            stop_event = FakeStopEvent()
            cycles = self.simulator.run_forever(database, stop_event=stop_event, max_cycles=2)
            self.assertEqual(cycles, 2)
            self.assertEqual(stop_event.timeouts, [5])
            self.assertEqual(len(database.get_readings()), 20)

    def test_custom_interval_and_cycle_callback(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "test.sqlite3")
            stop_event = FakeStopEvent()
            received = []
            self.simulator.run_forever(
                database,
                interval_seconds=2.5,
                stop_event=stop_event,
                max_cycles=2,
                on_cycle=received.append,
            )
            self.assertEqual(stop_event.timeouts, [2.5])
            self.assertEqual([len(batch) for batch in received], [10, 10])


if __name__ == "__main__":
    unittest.main()

"""Generate canonical sensor readings for classrooms 101–110."""

import argparse
from datetime import datetime, timezone
import json
import random
import threading
import time
from pathlib import Path
from typing import Callable

from database.db import Database
from shared.data_contract import CLASSROOM_IDS, DEFAULT_CAPACITY, validate_sensor_reading


class SensorSimulator:
    """Rule-based sensor simulator with an immediate first sample."""

    def __init__(
        self,
        capacity: int = DEFAULT_CAPACITY,
        seed: int | None = 7,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.capacity = capacity
        self._random = random.Random(seed)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._cycle = 0

    @staticmethod
    def _timestamp(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("Simulator clock must return a timezone-aware datetime.")
        return value.astimezone(timezone.utc).isoformat(timespec="seconds")

    def generate_reading(self, classroom_id: int, timestamp: str | None = None) -> dict:
        """Generate one reading, useful for testing or isolated agent calls."""
        if classroom_id not in CLASSROOM_IDS:
            raise ValueError("classroom_id must be an integer from 101 through 110.")
        stamp = timestamp or self._timestamp(self._clock())
        scenario = (classroom_id - CLASSROOM_IDS[0] + self._cycle) % 4

        if scenario == 0:  # Empty room with devices left on.
            occupancy, motion = 0, False
            devices = {"lights": True, "fans": True, "ac": True}
            co2_ppm = self._random.randint(420, 600)
            temperature_c = self._random.uniform(27.0, 33.0)
            energy_kwh = self._random.uniform(1.8, 3.5)
        elif scenario == 1:  # Normal occupied room.
            occupancy, motion = self._random.randint(8, 30), True
            devices = {"lights": True, "fans": True, "ac": self._random.choice([True, False])}
            co2_ppm = self._random.randint(520, 900)
            temperature_c = self._random.uniform(23.0, 29.0)
            energy_kwh = self._random.uniform(0.25, 1.2)
        elif scenario == 2:  # Occupied room needing air/thermal attention.
            occupancy, motion = self._random.randint(12, 34), True
            devices = {"lights": True, "fans": True, "ac": self._random.choice([True, False])}
            co2_ppm = self._random.randint(1050, 1600)
            temperature_c = self._random.uniform(30.0, 35.0)
            energy_kwh = self._random.uniform(0.8, 2.5)
        else:  # Empty room with devices off.
            occupancy, motion = 0, False
            devices = {"lights": False, "fans": False, "ac": False}
            co2_ppm = self._random.randint(410, 520)
            temperature_c = self._random.uniform(24.0, 30.0)
            energy_kwh = self._random.uniform(0.02, 0.2)

        return validate_sensor_reading(
            {
                "classroom_id": classroom_id,
                "timestamp": stamp,
                "occupancy": occupancy,
                "capacity": self.capacity,
                "pir_motion": motion,
                "co2_ppm": co2_ppm,
                "temperature_c": round(temperature_c, 2),
                "energy_kwh": round(energy_kwh, 3),
                "devices": devices,
            }
        )

    def generate_all(self) -> list[dict]:
        """Generate one reading for every classroom using a shared UTC time."""
        timestamp = self._timestamp(self._clock())
        records = [self.generate_reading(room_id, timestamp) for room_id in CLASSROOM_IDS]
        self._cycle += 1
        return records

    def run_once(self, database: Database | str | Path) -> list[dict]:
        """Generate and save a complete ten-classroom cycle."""
        db = database if isinstance(database, Database) else Database(database)
        records = self.generate_all()
        for record in records:
            db.insert_reading(record)
        return records

    def run_forever(
        self,
        database: Database | str | Path,
        interval_seconds: float = 5,
        stop_event=None,
        max_cycles: int | None = None,
        on_cycle: Callable[[list[dict]], None] | None = None,
    ) -> int:
        """Save cycles every five seconds by default; return completed cycle count."""
        if interval_seconds <= 0:
            raise ValueError("interval_seconds must be greater than zero.")
        if max_cycles is not None and max_cycles < 1:
            raise ValueError("max_cycles must be at least 1 or None.")
        stop_event = stop_event or threading.Event()
        cycles = 0
        while not stop_event.is_set():
            records = self.run_once(database)
            cycles += 1
            if on_cycle is not None:
                on_cycle(records)
            if max_cycles is not None and cycles >= max_cycles:
                break
            if stop_event.wait(interval_seconds):
                break
        return cycles


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="database/watt_ai.sqlite3", help="SQLite file path")
    parser.add_argument("--interval", type=float, default=5, help="Seconds between readings")
    parser.add_argument("--once", action="store_true", help="Save one ten-classroom cycle and exit")
    arguments = parser.parse_args()

    database = Database(arguments.database)
    simulator = SensorSimulator()
    if arguments.once:
        records = simulator.run_once(database)
        print(json.dumps(records, indent=2))
    else:
        print(f"Saving classroom readings every {arguments.interval:g} seconds. Press Ctrl+C to stop.")
        try:
            simulator.run_forever(database, interval_seconds=arguments.interval)
        except KeyboardInterrupt:
            print("Simulator stopped.")


if __name__ == "__main__":
    main()

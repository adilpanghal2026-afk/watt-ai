"""SQLite persistence for the shared Day 1 sensor contract."""

import json
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any

from shared.data_contract import CLASSROOM_IDS, DEFAULT_CAPACITY, validate_sensor_reading


class Database:
    """Database helper that owns exactly two application tables."""

    def __init__(self, path: str | Path = "database/watt_ai.sqlite3") -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self):
        """Commit or roll back one operation and always close its file handle."""
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the classroom catalog and readings table, then seed 101–110."""
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS classrooms (
                    classroom_id INTEGER PRIMARY KEY CHECK (classroom_id BETWEEN 101 AND 110),
                    name TEXT NOT NULL,
                    capacity INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 200)
                );
                CREATE TABLE IF NOT EXISTS sensor_readings (
                    id INTEGER PRIMARY KEY,
                    classroom_id INTEGER NOT NULL REFERENCES classrooms(classroom_id),
                    timestamp TEXT NOT NULL,
                    occupancy INTEGER NOT NULL CHECK (occupancy >= 0),
                    capacity INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 200),
                    pir_motion INTEGER NOT NULL CHECK (pir_motion IN (0, 1)),
                    co2_ppm INTEGER NOT NULL CHECK (co2_ppm >= 0),
                    temperature_c REAL NOT NULL,
                    energy_kwh REAL NOT NULL CHECK (energy_kwh >= 0),
                    devices_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_sensor_readings_classroom_time
                    ON sensor_readings (classroom_id, timestamp DESC);
                """
            )
            connection.executemany(
                "INSERT OR IGNORE INTO classrooms (classroom_id, name, capacity) VALUES (?, ?, ?)",
                [(classroom_id, f"Classroom {classroom_id}", DEFAULT_CAPACITY) for classroom_id in CLASSROOM_IDS],
            )

    def list_classrooms(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT classroom_id, name, capacity FROM classrooms ORDER BY classroom_id"
            ).fetchall()
        return [dict(row) for row in rows]

    def insert_reading(self, reading: dict[str, Any]) -> int:
        """Validate and insert one sensor record; return its SQLite row id."""
        record = validate_sensor_reading(reading)
        with self._connection() as connection:
            room = connection.execute(
                "SELECT capacity FROM classrooms WHERE classroom_id = ?", (record["classroom_id"],)
            ).fetchone()
            if room is None:
                raise ValueError(f"Unknown classroom_id: {record['classroom_id']}")
            if record["capacity"] != room["capacity"]:
                raise ValueError(
                    f"capacity for classroom {record['classroom_id']} must be {room['capacity']}."
                )
            cursor = connection.execute(
                """INSERT INTO sensor_readings (
                    classroom_id, timestamp, occupancy, capacity, pir_motion, co2_ppm,
                    temperature_c, energy_kwh, devices_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    record["classroom_id"], record["timestamp"], record["occupancy"],
                    record["capacity"], int(record["pir_motion"]), record["co2_ppm"],
                    record["temperature_c"], record["energy_kwh"],
                    json.dumps(record["devices"], sort_keys=True),
                ),
            )
            return int(cursor.lastrowid)

    def get_readings(
        self, classroom_id: int | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]:
        """Return records in the canonical dictionary shape, newest first."""
        if limit is not None and (
            isinstance(limit, bool) or not isinstance(limit, int) or limit < 0
        ):
            raise ValueError("limit must be a non-negative integer or None.")
        query = """SELECT classroom_id, timestamp, occupancy, capacity, pir_motion, co2_ppm,
                   temperature_c, energy_kwh, devices_json FROM sensor_readings"""
        parameters: list[Any] = []
        if classroom_id is not None:
            query += " WHERE classroom_id = ?"
            parameters.append(classroom_id)
        query += " ORDER BY timestamp DESC, id DESC"
        if limit is not None:
            query += " LIMIT ?"
            parameters.append(limit)
        with self._connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [
            {
                "classroom_id": row["classroom_id"],
                "timestamp": row["timestamp"],
                "occupancy": row["occupancy"],
                "capacity": row["capacity"],
                "pir_motion": bool(row["pir_motion"]),
                "co2_ppm": row["co2_ppm"],
                "temperature_c": row["temperature_c"],
                "energy_kwh": row["energy_kwh"],
                "devices": json.loads(row["devices_json"]),
            }
            for row in rows
        ]

    def get_latest_readings(self) -> list[dict[str, Any]]:
        """Return the latest saved record for each seeded classroom."""
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT r.classroom_id, r.timestamp, r.occupancy, r.capacity,
                          r.pir_motion, r.co2_ppm, r.temperature_c, r.energy_kwh, r.devices_json
                   FROM sensor_readings AS r
                   JOIN (
                       SELECT classroom_id, MAX(id) AS latest_id
                       FROM sensor_readings GROUP BY classroom_id
                   ) AS latest ON latest.latest_id = r.id
                   ORDER BY r.classroom_id"""
            ).fetchall()
        return [
            {
                "classroom_id": row["classroom_id"],
                "timestamp": row["timestamp"],
                "occupancy": row["occupancy"],
                "capacity": row["capacity"],
                "pir_motion": bool(row["pir_motion"]),
                "co2_ppm": row["co2_ppm"],
                "temperature_c": row["temperature_c"],
                "energy_kwh": row["energy_kwh"],
                "devices": json.loads(row["devices_json"]),
            }
            for row in rows
        ]


def initialize_database(path: str | Path = "database/watt_ai.sqlite3") -> Database:
    """Convenience function used by the simulator and scripts."""
    return Database(path)

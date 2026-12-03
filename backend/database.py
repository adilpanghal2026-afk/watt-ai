"""SQLite persistence for WATT AI's simulated rooms, readings and decisions."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from datetime import datetime, timezone


ROOM_SEEDS = (
    ("CLASSROOM_204", "Classroom 204", 40, "empty_waste"),
    ("CLASSROOM_205", "Classroom 205", 36, "occupied"),
    ("CLASSROOM_301", "Classroom 301", 32, "empty_safe"),
    ("CLASSROOM_302", "Classroom 302", 42, "high_consumption"),
)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS classrooms (
                    room_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    scenario TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS devices (
                    room_id TEXT NOT NULL REFERENCES classrooms(room_id),
                    device TEXT NOT NULL,
                    is_on INTEGER NOT NULL DEFAULT 0,
                    setpoint_c REAL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (room_id, device)
                );
                CREATE TABLE IF NOT EXISTS readings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id TEXT NOT NULL REFERENCES classrooms(room_id),
                    created_at TEXT NOT NULL,
                    scenario TEXT NOT NULL,
                    occupancy INTEGER NOT NULL,
                    pir_motion INTEGER NOT NULL,
                    co2_ppm INTEGER NOT NULL,
                    temperature_c REAL NOT NULL,
                    energy_kwh REAL NOT NULL,
                    lights_on INTEGER NOT NULL,
                    fans_on INTEGER NOT NULL,
                    ac_on INTEGER NOT NULL,
                    ac_setpoint_c REAL
                );
                CREATE INDEX IF NOT EXISTS readings_room_time
                    ON readings(room_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS agent_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    room_id TEXT NOT NULL REFERENCES classrooms(room_id),
                    agent TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_room_time
                    ON agent_events(room_id, created_at DESC, id DESC);
                CREATE TABLE IF NOT EXISTS actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id TEXT NOT NULL REFERENCES classrooms(room_id),
                    created_at TEXT NOT NULL,
                    decided_at TEXT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    device TEXT NOT NULL,
                    command TEXT NOT NULL,
                    target_value REAL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    result TEXT
                );
                CREATE INDEX IF NOT EXISTS actions_room_status
                    ON actions(room_id, status, id DESC);
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action_id INTEGER NOT NULL UNIQUE REFERENCES actions(id),
                    room_id TEXT NOT NULL REFERENCES classrooms(room_id),
                    created_at TEXT NOT NULL,
                    before_kwh REAL NOT NULL,
                    estimated_after_kwh REAL NOT NULL,
                    estimated_saved_kwh REAL NOT NULL
                );
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM classrooms").fetchone()[0]
            if count == 0:
                self._seed(conn)

    @staticmethod
    def _seed(conn):
        now = utc_now()
        initial_devices = {
            "empty_waste": {"lights": (1, None), "fans": (1, None), "ac": (1, 20.0)},
            "occupied": {"lights": (1, None), "fans": (1, None), "ac": (1, 26.0)},
            "empty_safe": {"lights": (0, None), "fans": (0, None), "ac": (0, 26.0)},
            "high_consumption": {"lights": (1, None), "fans": (1, None), "ac": (1, 19.0)},
            "mixed": {"lights": (1, None), "fans": (1, None), "ac": (1, 25.0)},
        }
        for room_id, name, capacity, scenario in ROOM_SEEDS:
            conn.execute(
                "INSERT INTO classrooms(room_id, name, capacity, scenario, updated_at) VALUES (?, ?, ?, ?, ?)",
                (room_id, name, capacity, scenario, now),
            )
            for device, (is_on, setpoint) in initial_devices[scenario].items():
                conn.execute(
                    "INSERT INTO devices(room_id, device, is_on, setpoint_c, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (room_id, device, is_on, setpoint, now),
                )

    def list_classrooms(self):
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM classrooms ORDER BY room_id").fetchall()
        return [dict(row) for row in rows]

    def get_classroom(self, room_id):
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM classrooms WHERE room_id = ?", (room_id,)).fetchone()
        return dict(row) if row else None

    def set_scenario(self, room_id, scenario):
        defaults = {
            "empty_waste": {"lights": (1, None), "fans": (1, None), "ac": (1, 20.0)},
            "occupied": {"lights": (1, None), "fans": (1, None), "ac": (1, 26.0)},
            "empty_safe": {"lights": (0, None), "fans": (0, None), "ac": (0, 26.0)},
            "high_consumption": {"lights": (1, None), "fans": (1, None), "ac": (1, 19.0)},
            "mixed": {"lights": (1, None), "fans": (1, None), "ac": (1, 25.0)},
        }
        if scenario not in defaults:
            raise ValueError("Choose one of the supported simulation scenarios.")
        with self.connection() as conn:
            exists = conn.execute("SELECT 1 FROM classrooms WHERE room_id = ?", (room_id,)).fetchone()
            if not exists:
                raise KeyError("Classroom not found.")
            now = utc_now()
            conn.execute(
                "UPDATE classrooms SET scenario = ?, updated_at = ? WHERE room_id = ?",
                (scenario, now, room_id),
            )
            for device, (is_on, setpoint) in defaults[scenario].items():
                conn.execute(
                    "UPDATE devices SET is_on = ?, setpoint_c = ?, updated_at = ? WHERE room_id = ? AND device = ?",
                    (is_on, setpoint, now, room_id, device),
                )
            conn.execute(
                "UPDATE actions SET status = 'rejected', decided_at = ?, result = 'Expired when the simulation scenario changed.' WHERE room_id = ? AND status = 'pending'",
                (now, room_id),
            )
        return self.get_classroom(room_id)

    def get_devices(self, room_id):
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT device, is_on, setpoint_c FROM devices WHERE room_id = ? ORDER BY device",
                (room_id,),
            ).fetchall()
        devices = {row["device"]: bool(row["is_on"]) for row in rows}
        ac = next((row for row in rows if row["device"] == "ac"), None)
        devices["ac_setpoint_c"] = ac["setpoint_c"] if ac else None
        return devices

    def update_device(self, room_id, device, is_on=None, setpoint_c=None):
        if device not in {"lights", "fans", "ac"}:
            raise ValueError("Device must be lights, fans or ac.")
        with self.connection() as conn:
            exists = conn.execute(
                "SELECT 1 FROM devices WHERE room_id = ? AND device = ?", (room_id, device)
            ).fetchone()
            if not exists:
                raise KeyError("Classroom or device not found.")
            if is_on is not None:
                conn.execute(
                    "UPDATE devices SET is_on = ?, updated_at = ? WHERE room_id = ? AND device = ?",
                    (int(bool(is_on)), utc_now(), room_id, device),
                )
            if setpoint_c is not None:
                if device != "ac":
                    raise ValueError("Only the AC supports a temperature setpoint.")
                conn.execute(
                    "UPDATE devices SET setpoint_c = ?, updated_at = ? WHERE room_id = ? AND device = 'ac'",
                    (float(setpoint_c), utc_now(), room_id),
                )
        return self.get_devices(room_id)

    def add_reading(self, room_id, reading):
        created_at = utc_now()
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO readings(
                    room_id, created_at, scenario, occupancy, pir_motion, co2_ppm,
                    temperature_c, energy_kwh, lights_on, fans_on, ac_on, ac_setpoint_c
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    room_id,
                    created_at,
                    reading["scenario"],
                    reading["occupancy"],
                    int(reading["pir_motion"]),
                    reading["co2_ppm"],
                    reading["temperature"],
                    reading["energy"],
                    int(reading["devices"]["lights"]),
                    int(reading["devices"]["fans"]),
                    int(reading["devices"]["ac"]),
                    reading["devices"].get("ac_setpoint_c"),
                ),
            )
            reading_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        return {**reading, "id": reading_id, "created_at": created_at}

    def _reading_dict(self, row):
        return {
            "id": row["id"],
            "room_id": row["room_id"],
            "created_at": row["created_at"],
            "scenario": row["scenario"],
            "occupancy": row["occupancy"],
            "pir_motion": bool(row["pir_motion"]),
            "co2_ppm": row["co2_ppm"],
            "temperature": row["temperature_c"],
            "energy": row["energy_kwh"],
            "devices": {
                "lights": bool(row["lights_on"]),
                "fans": bool(row["fans_on"]),
                "ac": bool(row["ac_on"]),
                "ac_setpoint_c": row["ac_setpoint_c"],
            },
        }

    def recent_readings(self, room_id, limit=30):
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM readings WHERE room_id = ? ORDER BY id DESC LIMIT ?",
                (room_id, int(limit)),
            ).fetchall()
        return [self._reading_dict(row) for row in reversed(rows)]

    def latest_reading(self, room_id):
        readings = self.recent_readings(room_id, 1)
        return readings[-1] if readings else None

    def log_event(self, run_id, room_id, agent, status, summary):
        with self.connection() as conn:
            conn.execute(
                "INSERT INTO agent_events(run_id, room_id, agent, status, summary, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (run_id, room_id, agent, status, summary, utc_now()),
            )

    def recent_events(self, room_id, limit=24):
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_events WHERE room_id = ? ORDER BY id DESC LIMIT ?",
                (room_id, int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_pending_actions(self, room_id, plan):
        now = utc_now()
        with self.connection() as conn:
            for item in plan:
                match = conn.execute(
                    """SELECT id FROM actions WHERE room_id = ? AND device = ? AND command = ?
                       AND COALESCE(target_value, -1) = COALESCE(?, -1) AND status = 'pending'""",
                    (room_id, item["device"], item["command"], item.get("target_value")),
                ).fetchone()
                if not match:
                    conn.execute(
                        """INSERT INTO actions(room_id, created_at, title, description, device, command, target_value)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (
                            room_id,
                            now,
                            item["title"],
                            item["description"],
                            item["device"],
                            item["command"],
                            item.get("target_value"),
                        ),
                    )
        return self.pending_actions(room_id)

    def _action_dict(self, row):
        return dict(row)

    def get_action(self, action_id):
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM actions WHERE id = ?", (int(action_id),)).fetchone()
        return self._action_dict(row) if row else None

    def pending_actions(self, room_id):
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM actions WHERE room_id = ? AND status = 'pending' ORDER BY id",
                (room_id,),
            ).fetchall()
        return [self._action_dict(row) for row in rows]

    def recent_actions(self, room_id, limit=50):
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT a.*, e.before_kwh, e.estimated_after_kwh, e.estimated_saved_kwh
                   FROM actions a LEFT JOIN evaluations e ON e.action_id = a.id
                   WHERE a.room_id = ? ORDER BY a.id DESC LIMIT ?""",
                (room_id, int(limit)),
            ).fetchall()
        return [self._action_dict(row) for row in rows]

    def finish_action(self, action_id, status, result, before_kwh=None, after_kwh=None):
        with self.connection() as conn:
            action = conn.execute("SELECT * FROM actions WHERE id = ?", (int(action_id),)).fetchone()
            if not action:
                raise KeyError("Recommendation not found.")
            if action["status"] != "pending":
                raise ValueError("This recommendation has already been decided.")
            decided_at = utc_now()
            conn.execute(
                "UPDATE actions SET status = ?, decided_at = ?, result = ? WHERE id = ?",
                (status, decided_at, result, int(action_id)),
            )
            if status == "approved":
                before = max(0.0, float(before_kwh or 0))
                after = max(0.0, float(after_kwh or 0))
                conn.execute(
                    """INSERT INTO evaluations(action_id, room_id, created_at, before_kwh,
                       estimated_after_kwh, estimated_saved_kwh) VALUES (?, ?, ?, ?, ?, ?)""",
                    (int(action_id), action["room_id"], decided_at, before, after, max(0.0, before - after)),
                )
        return self.get_action(action_id)

    def recent_evaluations(self, room_id, limit=20):
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT e.*, a.title, a.device FROM evaluations e
                   JOIN actions a ON a.id = e.action_id
                   WHERE e.room_id = ? ORDER BY e.id DESC LIMIT ?""",
                (room_id, int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def reading_count(self, room_id):
        with self.connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM readings WHERE room_id = ?", (room_id,)).fetchone()[0]

    def total_energy(self, room_id):
        with self.connection() as conn:
            value = conn.execute(
                "SELECT COALESCE(SUM(energy_kwh), 0) FROM readings WHERE room_id = ?",
                (room_id,),
            ).fetchone()[0]
        return round(float(value), 2)

"""Canonical classroom sensor record shared by agents and simulator."""

from datetime import datetime
import math


CLASSROOM_IDS = tuple(range(101, 111))
DEFAULT_CAPACITY = 40
DEVICE_FIELDS = ("lights", "fans", "ac")
SENSOR_FIELDS = (
    "classroom_id",
    "timestamp",
    "occupancy",
    "capacity",
    "pir_motion",
    "co2_ppm",
    "temperature_c",
    "energy_kwh",
    "devices",
)


def validate_sensor_reading(reading):
    """Validate and copy a reading; raise ValueError with a useful field message."""
    if not isinstance(reading, dict):
        raise ValueError("A sensor reading must be a dictionary.")

    missing = [field for field in SENSOR_FIELDS if field not in reading]
    if missing:
        raise ValueError("Missing sensor fields: " + ", ".join(missing))

    classroom_id = reading["classroom_id"]
    if isinstance(classroom_id, bool) or not isinstance(classroom_id, int) or classroom_id not in CLASSROOM_IDS:
        raise ValueError("classroom_id must be an integer from 101 through 110.")

    timestamp = reading["timestamp"]
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be an ISO 8601 string with a timezone.")
    try:
        parsed_timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("timestamp must be an ISO 8601 string with a timezone.") from error
    if parsed_timestamp.tzinfo is None:
        raise ValueError("timestamp must include a timezone.")

    capacity = reading["capacity"]
    occupancy = reading["occupancy"]
    if isinstance(capacity, bool) or not isinstance(capacity, int) or not 1 <= capacity <= 200:
        raise ValueError("capacity must be an integer between 1 and 200.")
    if isinstance(occupancy, bool) or not isinstance(occupancy, int) or not 0 <= occupancy <= capacity:
        raise ValueError("occupancy must be an integer between 0 and capacity.")

    if not isinstance(reading["pir_motion"], bool):
        raise ValueError("pir_motion must be a boolean.")
    if isinstance(reading["co2_ppm"], bool) or not isinstance(reading["co2_ppm"], int) or reading["co2_ppm"] < 0:
        raise ValueError("co2_ppm must be a non-negative integer.")

    temperature = reading["temperature_c"]
    energy = reading["energy_kwh"]
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(temperature):
        raise ValueError("temperature_c must be a finite number.")
    if isinstance(energy, bool) or not isinstance(energy, (int, float)) or not math.isfinite(energy) or energy < 0:
        raise ValueError("energy_kwh must be a finite non-negative number.")

    devices = reading["devices"]
    if not isinstance(devices, dict) or set(devices) != set(DEVICE_FIELDS):
        raise ValueError("devices must contain exactly lights, fans and ac.")
    if any(not isinstance(devices[field], bool) for field in DEVICE_FIELDS):
        raise ValueError("Each devices value must be a boolean.")

    return {
        "classroom_id": classroom_id,
        "timestamp": parsed_timestamp.isoformat(timespec="seconds"),
        "occupancy": occupancy,
        "capacity": capacity,
        "pir_motion": reading["pir_motion"],
        "co2_ppm": reading["co2_ppm"],
        "temperature_c": float(temperature),
        "energy_kwh": float(energy),
        "devices": {field: devices[field] for field in DEVICE_FIELDS},
    }

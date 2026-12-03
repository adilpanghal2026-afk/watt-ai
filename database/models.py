"""Small data models shared by the SQLite layer."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Classroom:
    classroom_id: int
    name: str
    capacity: int = 40


@dataclass(frozen=True)
class SensorReading:
    classroom_id: int
    timestamp: str
    occupancy: int
    capacity: int
    pir_motion: bool
    co2_ppm: int
    temperature_c: float
    energy_kwh: float
    devices: dict[str, bool]

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "SensorReading":
        return cls(**record)

    def to_record(self) -> dict[str, Any]:
        return {
            "classroom_id": self.classroom_id,
            "timestamp": self.timestamp,
            "occupancy": self.occupancy,
            "capacity": self.capacity,
            "pir_motion": self.pir_motion,
            "co2_ppm": self.co2_ppm,
            "temperature_c": self.temperature_c,
            "energy_kwh": self.energy_kwh,
            "devices": dict(self.devices),
        }

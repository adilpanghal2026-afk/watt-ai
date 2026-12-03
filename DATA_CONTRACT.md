# WATT AI Day 1 sensor data contract

The approved blueprint file was not present in the workspace. This is the minimal contract inferred from the December 2 briefing; the simulator, database and agents all use this same shape. It should be checked against the team blueprint before later integration.

## Sensor record

| Field | Type | Meaning |
| --- | --- | --- |
| `classroom_id` | integer, 101–110 | Classroom identifier. |
| `timestamp` | ISO 8601 string with timezone | When this sample was generated; simulator emits UTC. |
| `occupancy` | integer, 0–`capacity` | Simulated number of people in the room. |
| `capacity` | integer | Maximum room occupancy used to validate the count. Day 1 seeds each room with 40. |
| `pir_motion` | boolean | Simulated PIR motion state. |
| `co2_ppm` | non-negative integer | Simulated CO₂ concentration in parts per million. |
| `temperature_c` | finite number | Simulated room temperature in degrees Celsius. |
| `energy_kwh` | finite, non-negative number | Simulated electricity use for this sample interval, in kWh. |
| `devices` | object of booleans | Simulated `lights`, `fans` and `ac` on/off states. |

Example:

```json
{
  "classroom_id": 101,
  "timestamp": "2026-12-02T09:00:00+00:00",
  "occupancy": 0,
  "capacity": 40,
  "pir_motion": false,
  "co2_ppm": 438,
  "temperature_c": 32.4,
  "energy_kwh": 5.18,
  "devices": {"lights": true, "fans": true, "ac": true}
}
```

The contract is implemented and validated in `shared/data_contract.py`. SQLite stores the classroom catalog and sensor readings in exactly two application tables: `classrooms` and `sensor_readings`.

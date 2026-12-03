"""Classify energy, air quality and comfort conditions from one reading."""

from shared.data_contract import validate_sensor_reading


class AnalysisAgent:
    """Applies predictable Day 1 rules; it does not call external AI APIs."""

    def run(self, sensor_reading: dict) -> dict:
        reading = validate_sensor_reading(sensor_reading)
        issues = []
        active_devices = [name for name, enabled in reading["devices"].items() if enabled]

        if (
            reading["occupancy"] == 0
            and active_devices
            and reading["energy_kwh"] >= 0.5
        ):
            issues.append("empty_room_energy_waste")
        if reading["co2_ppm"] > 1000:
            issues.append("high_co2")
        if reading["temperature_c"] > 30:
            issues.append("high_temperature")
        if reading["occupancy"] > 0 and reading["energy_kwh"] > 2.0:
            issues.append("high_energy_use")

        return {
            "classroom_id": reading["classroom_id"],
            "status": "attention" if issues else "normal",
            "issues": issues,
            "metrics": {
                "occupancy": reading["occupancy"],
                "co2_ppm": reading["co2_ppm"],
                "temperature_c": reading["temperature_c"],
                "energy_kwh": reading["energy_kwh"],
                "active_devices": active_devices,
            },
        }

    __call__ = run

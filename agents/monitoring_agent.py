"""Validate sensor input and flag readings that need attention."""

from shared.data_contract import validate_sensor_reading


class MonitoringAgent:
    """Owns input validation and simple sensor threshold checks."""

    def run(self, sensor_reading: dict) -> dict:
        reading = validate_sensor_reading(sensor_reading)
        alerts = []
        if reading["co2_ppm"] > 1200:
            alerts.append({"code": "high_co2", "value": reading["co2_ppm"]})
        if reading["temperature_c"] > 35:
            alerts.append({"code": "high_temperature", "value": reading["temperature_c"]})
        return {
            "classroom_id": reading["classroom_id"],
            "status": "alert" if alerts else "normal",
            "alerts": alerts,
            "reading": reading,
        }

    __call__ = run

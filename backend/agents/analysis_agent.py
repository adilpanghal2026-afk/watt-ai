class AnalysisAgent:
    """Detects waste and unusually high energy use from simulated readings."""

    name = "Detection Agent"

    def analyze(self, data):
        occupancy = int(data["occupancy"])
        energy = float(data["energy"])
        devices = data.get("devices", {})

        if occupancy == 0 and energy > 1.0 and any(devices.get(key) for key in ("lights", "fans", "ac")):
            return {
                "status": "WASTAGE DETECTED",
                "message": "The room is empty while devices are using energy. Suggested controls will stay pending until a person approves them.",
                "severity": "HIGH",
                "finding": "empty_room_with_active_devices",
            }

        if occupancy > 0 and (energy > 5.0 or data["temperature"] > 30):
            return {
                "status": "HIGH CONSUMPTION",
                "message": "Energy or temperature is above the prototype's comfort range. Review the suggested efficiency adjustment.",
                "severity": "MEDIUM",
                "finding": "occupied_high_load",
            }

        return {
            "status": "NORMAL",
            "message": "Energy use is within the prototype's expected range for this simulated reading.",
            "severity": "LOW",
            "finding": "normal",
        }

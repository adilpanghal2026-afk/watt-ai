class OccupancyAgent:
    """Combines simulated headcount and PIR status into a room-use state."""

    name = "Occupancy Agent"

    def assess(self, reading, capacity):
        people = max(0, min(int(reading["occupancy"]), int(capacity)))
        occupied = people > 0 or bool(reading["pir_motion"])
        return {
            "people": people,
            "occupied": occupied,
            "capacity": int(capacity),
            "utilization_percent": round(people / max(1, int(capacity)) * 100),
            "confidence": "simulated",
        }

"""Deterministic-shape, simulated classroom sensors. No hardware is accessed."""

import random


SCENARIOS = {
    "empty_waste": "Empty room, devices left on",
    "occupied": "Occupied classroom",
    "empty_safe": "Empty room, devices off",
    "high_consumption": "Occupied room, unusually high energy use",
    "mixed": "Mixed scenarios for a live demo",
}


class SensorSimulator:
    DEVICE_LOADS_KWH = {"lights": 0.85, "fans": 0.7, "ac": 2.25}

    def __init__(self, rng=None):
        self.rng = rng or random.Random()

    def generate(self, classroom, devices):
        scenario = classroom["scenario"]
        if scenario == "mixed":
            scenario = self.rng.choice(("empty_waste", "occupied", "empty_safe", "high_consumption"))

        capacity = int(classroom["capacity"])
        if scenario in {"empty_waste", "empty_safe"}:
            occupancy = 0
        elif scenario == "high_consumption":
            occupancy = self.rng.randint(max(1, capacity // 2), capacity)
        else:
            occupancy = self.rng.randint(max(1, capacity // 4), max(2, capacity * 3 // 4))

        if scenario == "empty_waste":
            temperature = round(self.rng.uniform(30.5, 33.5), 1)
            co2 = self.rng.randint(410, 470)
        elif scenario == "empty_safe":
            temperature = round(self.rng.uniform(22.5, 25.5), 1)
            co2 = self.rng.randint(405, 455)
        elif scenario == "high_consumption":
            temperature = round(self.rng.uniform(30.5, 35.0), 1)
            co2 = self.rng.randint(800, 1250)
        else:
            temperature = round(self.rng.uniform(24.0, 29.0), 1)
            co2 = self.rng.randint(470, 850)

        current_devices = {
            "lights": bool(devices.get("lights", False)),
            "fans": bool(devices.get("fans", False)),
            "ac": bool(devices.get("ac", False)),
            "ac_setpoint_c": devices.get("ac_setpoint_c"),
        }
        energy = self.estimate_energy(
            {"occupancy": occupancy, "scenario": scenario}, current_devices
        )
        return {
            "room_id": classroom["room_id"],
            "scenario": scenario,
            "occupancy": occupancy,
            "pir_motion": occupancy > 0,
            "co2_ppm": co2,
            "temperature": temperature,
            "energy": energy,
            "devices": current_devices,
        }

    def estimate_energy(self, reading, devices):
        """Estimate one simulated interval's use from device state and room use."""
        energy = 0.18 + sum(
            load for device, load in self.DEVICE_LOADS_KWH.items() if devices.get(device)
        )
        energy += max(0, int(reading.get("occupancy", 0))) * 0.012
        if devices.get("ac"):
            setpoint = devices.get("ac_setpoint_c")
            if setpoint is not None:
                energy += max(0, 26.0 - float(setpoint)) * 0.18
        if reading.get("scenario") == "high_consumption":
            energy += 0.9
        return round(energy + self.rng.uniform(0.02, 0.16), 2)

    def energy_breakdown(self, reading):
        """Return a transparent component estimate for the current sample."""
        devices = reading.get("devices", {})
        scenario = reading.get("scenario")
        base = 0.18 + max(0, int(reading.get("occupancy", 0))) * 0.012
        if scenario == "high_consumption":
            base += 0.9
        ac_load = self.DEVICE_LOADS_KWH["ac"] if devices.get("ac") else 0.0
        if devices.get("ac") and devices.get("ac_setpoint_c") is not None:
            ac_load += max(0, 26.0 - float(devices["ac_setpoint_c"])) * 0.18
        return [
            {"device": "Base and occupancy", "energy": round(base, 2)},
            {"device": "Lights", "energy": self.DEVICE_LOADS_KWH["lights"] if devices.get("lights") else 0.0},
            {"device": "Fans", "energy": self.DEVICE_LOADS_KWH["fans"] if devices.get("fans") else 0.0},
            {"device": "AC", "energy": round(ac_load, 2)},
        ]

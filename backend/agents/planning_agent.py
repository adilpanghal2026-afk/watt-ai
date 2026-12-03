class PlanningAgent:
    """Turns findings into explainable, approval-gated simulated actions."""

    name = "Planning Agent"

    def create_plan(self, data, analysis, learning=None):
        learning = learning or {}
        suppressed = set(learning.get("suppressed_devices", []))
        plan = []
        devices = data.get("devices", {})

        if analysis["finding"] == "empty_room_with_active_devices":
            for device in ("lights", "fans", "ac"):
                if devices.get(device) and device not in suppressed:
                    plan.append(
                        {
                            "title": f"Turn off {device}",
                            "description": f"The classroom is empty. Turning off {device} is a simulated energy-saving action.",
                            "device": device,
                            "command": "off",
                            "target_value": None,
                        }
                    )

        if (
            analysis["finding"] == "occupied_high_load"
            and devices.get("ac")
            and devices.get("ac_setpoint_c") is not None
            and float(devices["ac_setpoint_c"]) < 25.5
            and "ac" not in suppressed
        ):
            plan.append(
                {
                    "title": "Set AC to 26°C",
                    "description": "Raise the simulated AC target to 26°C to reduce cooling load while the room is occupied.",
                    "device": "ac",
                    "command": "set_temperature",
                    "target_value": 26.0,
                }
            )

        return plan

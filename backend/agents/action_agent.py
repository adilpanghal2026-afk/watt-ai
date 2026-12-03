class SafetyBlocked(Exception):
    pass


class ActionAgent:
    """Stores recommendations and applies only actions approved by a person."""

    name = "Action Agent"

    def __init__(self, database, sensor_simulator, evaluation_agent):
        self.database = database
        self.sensor_simulator = sensor_simulator
        self.evaluation_agent = evaluation_agent

    def publish(self, room_id, plan):
        return self.database.create_pending_actions(room_id, plan)

    def decide(self, action_id, decision):
        action = self.database.get_action(action_id)
        if not action:
            raise KeyError("Recommendation not found.")
        if action["status"] != "pending":
            raise ValueError("This recommendation has already been decided.")

        room_id = action["room_id"]
        if decision == "reject":
            result = self.database.finish_action(
                action_id, "rejected", "Rejected by a person. No simulated device command was applied."
            )
            self.database.log_event(
                f"decision-{action_id}", room_id, self.name, "rejected", result["title"]
            )
            return result
        if decision != "approve":
            raise ValueError("Decision must be approve or reject.")

        latest = self.database.latest_reading(room_id)
        if not latest:
            raise SafetyBlocked("There is no current reading to validate this action.")
        if action["command"] == "off" and latest["occupancy"] > 0:
            result = self.database.finish_action(
                action_id,
                "rejected",
                "Safety check blocked this action because the latest reading shows the room is occupied.",
            )
            self.database.log_event(
                f"decision-{action_id}", room_id, self.name, "blocked", result["result"]
            )
            raise SafetyBlocked(result["result"])
        if action["command"] == "set_temperature" and latest["occupancy"] <= 0:
            result = self.database.finish_action(
                action_id,
                "rejected",
                "Safety check blocked the AC adjustment because the latest reading shows the room is empty.",
            )
            self.database.log_event(
                f"decision-{action_id}", room_id, self.name, "blocked", result["result"]
            )
            raise SafetyBlocked(result["result"])

        before = latest["energy"]
        if action["command"] == "off":
            devices = self.database.get_devices(room_id)
            if not devices.get(action["device"]):
                raise ValueError("That device is already off; refresh the dashboard and review the plan.")
            updated_devices = self.database.update_device(room_id, action["device"], is_on=False)
        elif action["command"] == "set_temperature":
            updated_devices = self.database.update_device(
                room_id, "ac", setpoint_c=action["target_value"]
            )
        else:
            raise ValueError("This simulated action type is not supported.")

        updated_reading = {**latest, "scenario": latest["scenario"]}
        after = self.sensor_simulator.estimate_energy(updated_reading, updated_devices)
        result = self.evaluation_agent.record(action, before, after)
        self.database.log_event(
            f"decision-{action_id}",
            room_id,
            self.name,
            "approved",
            f"Human approved {action['title']}; simulated state updated.",
        )
        self.database.log_event(
            f"decision-{action_id}",
            room_id,
            self.evaluation_agent.name,
            "complete",
            f"Estimated savings: {result['estimated_saved_kwh']:.2f} kWh for this interval.",
        )
        return result

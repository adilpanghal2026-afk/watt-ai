"""Runs the seven WATT AI agents in a traceable, approval-gated sequence."""

from uuid import uuid4


class WATTOrchestrator:
    def __init__(
        self,
        database,
        monitoring_agent,
        occupancy_agent,
        detection_agent,
        planning_agent,
        action_agent,
        evaluation_agent,
        learning_agent,
    ):
        self.database = database
        self.monitoring_agent = monitoring_agent
        self.occupancy_agent = occupancy_agent
        self.detection_agent = detection_agent
        self.planning_agent = planning_agent
        self.action_agent = action_agent
        self.evaluation_agent = evaluation_agent
        self.learning_agent = learning_agent

    def run_cycle(self, room_id):
        classroom = self.database.get_classroom(room_id)
        if not classroom:
            raise KeyError("Classroom not found.")
        run_id = uuid4().hex[:12]

        learning = self.learning_agent.learn(self.database.recent_actions(room_id))
        self.database.log_event(run_id, room_id, self.learning_agent.name, "complete", learning["note"])

        reading = self.monitoring_agent.collect(room_id)
        self.database.log_event(
            run_id,
            room_id,
            self.monitoring_agent.name,
            "complete",
            f"Stored simulated sensor sample #{reading['id']}.",
        )

        occupancy = self.occupancy_agent.assess(reading, classroom["capacity"])
        self.database.log_event(
            run_id,
            room_id,
            self.occupancy_agent.name,
            "complete",
            f"Room is {'occupied' if occupancy['occupied'] else 'empty'} ({occupancy['people']} of {occupancy['capacity']} people).",
        )

        analysis = self.detection_agent.analyze(reading)
        self.database.log_event(
            run_id,
            room_id,
            self.detection_agent.name,
            analysis["severity"].lower(),
            analysis["status"],
        )

        plan = self.planning_agent.create_plan(reading, analysis, learning)
        pending = self.action_agent.publish(room_id, plan)
        summary = f"Prepared {len(plan)} approval-gated recommendation(s)."
        self.database.log_event(run_id, room_id, self.planning_agent.name, "complete", summary)
        self.database.log_event(
            run_id,
            room_id,
            self.action_agent.name,
            "waiting" if pending else "idle",
            "Waiting for human approval." if pending else "No device command was needed.",
        )

        evaluation = self.evaluation_agent.summary(room_id)
        self.database.log_event(
            run_id,
            room_id,
            self.evaluation_agent.name,
            "complete",
            f"Reviewed {len(evaluation['evaluations'])} prior approved simulated action(s).",
        )
        return self.dashboard_payload(room_id, reading, occupancy, analysis, learning)

    def dashboard_payload(self, room_id, reading=None, occupancy=None, analysis=None, learning=None):
        classroom = self.database.get_classroom(room_id)
        latest = reading or self.database.latest_reading(room_id)
        if latest is None:
            return self.run_cycle(room_id)
        occupancy = occupancy or self.occupancy_agent.assess(latest, classroom["capacity"])
        analysis = analysis or self.detection_agent.analyze(latest)
        learning = learning or self.learning_agent.learn(self.database.recent_actions(room_id))
        history = self.database.recent_readings(room_id, 30)
        evaluations = self.evaluation_agent.summary(room_id)
        values = [item["energy"] for item in history]
        recent_actions = self.database.recent_actions(room_id, 12)
        reports = [
            {
                "time": item["created_at"],
                "scenario": item["scenario"],
                "occupancy": item["occupancy"],
                "temperature": item["temperature"],
                "co2_ppm": item["co2_ppm"],
                "energy": item["energy"],
            }
            for item in reversed(history[-10:])
        ]
        savings_comparison = [
            {
                "time": item["created_at"],
                "action": item["title"],
                "before": item["before_kwh"],
                "estimated_after": item["estimated_after_kwh"],
                "saved": item["estimated_saved_kwh"],
            }
            for item in reversed(evaluations["evaluations"])
        ]
        optimization_reports = [
            {
                "id": item["id"],
                "time": item["decided_at"] or item["created_at"],
                "title": item["title"],
                "device": item["device"],
                "status": item["status"],
                "result": item["result"],
                "before_kwh": item["before_kwh"],
                "estimated_after_kwh": item["estimated_after_kwh"],
                "estimated_saved_kwh": item["estimated_saved_kwh"],
            }
            for item in recent_actions
        ]
        return {
            "classroom": {
                "room_id": classroom["room_id"],
                "name": classroom["name"],
                "capacity": classroom["capacity"],
                "scenario": classroom["scenario"],
            },
            "scenario_options": [
                {"id": "empty_waste", "label": "Empty room · devices on"},
                {"id": "occupied", "label": "Occupied classroom"},
                {"id": "empty_safe", "label": "Empty room · devices off"},
                {"id": "high_consumption", "label": "High energy use"},
                {"id": "mixed", "label": "Mixed demo"},
            ],
            "readings": {
                **latest,
                "occupancy": occupancy["people"],
                "occupied": occupancy["occupied"],
                "capacity": occupancy["capacity"],
                "utilization_percent": occupancy["utilization_percent"],
            },
            "analysis": analysis,
            "recommendations": self.database.pending_actions(room_id),
            "actions": recent_actions,
            "agent_activity": self.database.recent_events(room_id, 28),
            "learning": learning,
            "analytics": {
                "total_readings": self.database.reading_count(room_id),
                "total_energy_kwh": self.database.total_energy(room_id),
                "average_energy": round(sum(values) / len(values), 2) if values else 0,
                "estimated_savings_kwh": evaluations["estimated_savings_kwh"],
                "estimated_savings_percent": evaluations["estimated_savings_percent"],
                "before_after": savings_comparison,
                "device_breakdown": self.action_agent.sensor_simulator.energy_breakdown(latest),
            },
            "history": [
                {
                    "time": item["created_at"],
                    "energy": item["energy"],
                    "occupancy": item["occupancy"],
                    "temperature": item["temperature"],
                }
                for item in history
            ],
            "reports": reports,
            "optimization_reports": optimization_reports,
            "simulation_notice": "All sensor readings, device states, actions and savings are simulated; this prototype does not control physical equipment.",
        }

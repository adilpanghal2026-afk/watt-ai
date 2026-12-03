import json
import tempfile
import unittest
from pathlib import Path
import random

from agents.analysis_agent import AnalysisAgent
from agents.learning_agent import LearningAgent
from agents.occupancy_agent import OccupancyAgent
from agents.planning_agent import PlanningAgent
from app import create_app
from sensors import SensorSimulator


class AgentModuleTests(unittest.TestCase):
    def test_sensor_scenarios_cover_empty_occupied_and_high_use(self):
        simulator = SensorSimulator(random.Random(7))
        cases = {
            "empty_waste": (0, True),
            "empty_safe": (0, False),
            "occupied": (1, True),
            "high_consumption": (1, True),
        }
        for scenario, (minimum_people, any_device_on) in cases.items():
            with self.subTest(scenario=scenario):
                reading = simulator.generate(
                    {"room_id": "TEST", "capacity": 40, "scenario": scenario},
                    {"lights": any_device_on, "fans": any_device_on, "ac": any_device_on, "ac_setpoint_c": 20},
                )
                self.assertGreaterEqual(reading["occupancy"], minimum_people)
                self.assertGreater(reading["energy"], 0)
                self.assertIn("co2_ppm", reading)
                self.assertIn("temperature", reading)

    def test_occupancy_agent_clamps_count_to_room_capacity(self):
        result = OccupancyAgent().assess({"occupancy": 55, "pir_motion": True}, 40)
        self.assertEqual(result["people"], 40)
        self.assertTrue(result["occupied"])
        self.assertEqual(result["utilization_percent"], 100)

    def test_detection_agent_distinguishes_waste_high_use_and_normal(self):
        agent = AnalysisAgent()
        empty = {"occupancy": 0, "energy": 4, "temperature": 25, "devices": {"lights": True}}
        hot = {"occupancy": 10, "energy": 6, "temperature": 32, "devices": {"ac": True}}
        normal = {"occupancy": 10, "energy": 2, "temperature": 25, "devices": {"lights": True}}
        self.assertEqual(agent.analyze(empty)["severity"], "HIGH")
        self.assertEqual(agent.analyze(hot)["severity"], "MEDIUM")
        self.assertEqual(agent.analyze(normal)["severity"], "LOW")

    def test_planning_agent_uses_learning_suppression_and_creates_safe_candidates(self):
        plan = PlanningAgent().create_plan(
            {"occupancy": 0, "devices": {"lights": True, "fans": True, "ac": True}},
            {"finding": "empty_room_with_active_devices"},
            {"suppressed_devices": ["lights"]},
        )
        self.assertEqual([item["device"] for item in plan], ["fans", "ac"])
        self.assertTrue(all(item["command"] == "off" for item in plan))

    def test_learning_agent_uses_human_decisions_not_expired_plans(self):
        history = [
            {"device": "lights", "status": "rejected", "result": "Rejected by a person."},
            {"device": "lights", "status": "rejected", "result": "Rejected by a person."},
            {"device": "fans", "status": "rejected", "result": "Expired when scenario changed."},
        ]
        result = LearningAgent().learn(history)
        self.assertEqual(result["suppressed_devices"], ["lights"])
        self.assertEqual(result["rejected_actions"], 2)


class WATTWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "test-watt.sqlite3"
        self.app = create_app(database_path)
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()
        self.database = self.app.extensions["watt_database"]

    def tearDown(self):
        self.temp_dir.cleanup()

    def get_dashboard(self, room_id="CLASSROOM_204"):
        return self.client.get(f"/api/dashboard?room_id={room_id}")

    def test_dashboard_runs_all_agents_and_persists_sensor_history(self):
        response = self.get_dashboard()
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["readings"]["occupancy"], 0)
        self.assertGreater(data["readings"]["energy"], 1)
        self.assertTrue(data["recommendations"])
        self.assertEqual(data["analytics"]["total_readings"], 1)
        agents = {event["agent"] for event in data["agent_activity"]}
        self.assertTrue(
            {
                "Monitoring Agent",
                "Occupancy Agent",
                "Detection Agent",
                "Planning Agent",
                "Action Agent",
                "Evaluation Agent",
                "Learning Agent",
            }.issubset(agents)
        )

    def test_approval_applies_only_simulated_command_and_records_estimate(self):
        data = self.get_dashboard().get_json()
        action = next(item for item in data["recommendations"] if item["device"] == "lights")

        response = self.client.post(
            f"/api/actions/{action['id']}/decision",
            data=json.dumps({"decision": "approve"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["action"]["status"], "approved")
        self.assertFalse(result["dashboard"]["readings"]["devices"]["lights"])
        self.assertGreater(result["action"]["estimated_saved_kwh"], 0)
        self.assertGreater(result["dashboard"]["analytics"]["estimated_savings_kwh"], 0)
        report = next(
            item for item in result["dashboard"]["optimization_reports"]
            if item["id"] == action["id"]
        )
        self.assertEqual(report["status"], "approved")
        self.assertIsNotNone(report["before_kwh"])
        self.assertIsNotNone(report["estimated_after_kwh"])

        duplicate = self.client.post(
            f"/api/actions/{action['id']}/decision", json={"decision": "approve"}
        )
        self.assertEqual(duplicate.status_code, 409)

    def test_rejection_does_not_change_device_state(self):
        data = self.get_dashboard().get_json()
        action = data["recommendations"][0]
        response = self.client.post(
            f"/api/actions/{action['id']}/decision",
            json={"decision": "reject"},
        )
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["action"]["status"], "rejected")
        self.assertTrue(result["dashboard"]["readings"]["devices"][action["device"]])
        self.assertEqual(result["dashboard"]["analytics"]["estimated_savings_kwh"], 0)

    def test_safety_guard_blocks_turning_off_devices_in_occupied_room(self):
        data = self.get_dashboard().get_json()
        action = data["recommendations"][0]
        with self.database.connection() as conn:
            conn.execute(
                "UPDATE readings SET occupancy = 12, pir_motion = 1 WHERE room_id = ?",
                ("CLASSROOM_204",),
            )

        response = self.client.post(
            f"/api/actions/{action['id']}/decision",
            json={"decision": "approve"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn("Safety check blocked", response.get_json()["error"])
        self.assertTrue(self.database.get_devices("CLASSROOM_204")[action["device"]])

    def test_scenario_selection_resets_devices_and_produces_expected_state(self):
        response = self.client.post(
            "/api/scenario",
            json={"room_id": "CLASSROOM_204", "scenario": "empty_safe"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["readings"]["scenario"], "empty_safe")
        self.assertFalse(data["readings"]["devices"]["lights"])
        self.assertEqual(data["readings"]["occupancy"], 0)
        self.assertFalse(data["recommendations"])

    def test_high_consumption_scenario_recommends_ac_efficiency_adjustment(self):
        response = self.client.post(
            "/api/scenario",
            json={"room_id": "CLASSROOM_302", "scenario": "high_consumption"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["analysis"]["severity"], "MEDIUM")
        self.assertTrue(any(item["command"] == "set_temperature" for item in data["recommendations"]))

    def test_manual_override_is_validated_and_updates_simulation(self):
        response = self.client.patch(
            "/api/rooms/CLASSROOM_204/devices",
            json={"device": "lights", "is_on": False},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["readings"]["devices"]["lights"])
        invalid = self.client.patch(
            "/api/rooms/CLASSROOM_204/devices",
            json={"device": "ac", "setpoint_c": 10},
        )
        self.assertEqual(invalid.status_code, 400)

    def test_classroom_selection_and_unknown_room(self):
        rooms = self.client.get("/api/classrooms").get_json()["classrooms"]
        self.assertEqual(len(rooms), 4)
        self.assertEqual(self.get_dashboard("NOT_A_ROOM").status_code, 404)

    def test_unknown_scenario_is_rejected(self):
        response = self.client.post(
            "/api/scenario",
            json={"room_id": "CLASSROOM_204", "scenario": "real_hardware"},
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()

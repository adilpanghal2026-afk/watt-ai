"""Unit tests for the three agents and their orchestrator."""

import unittest

from agents.analysis_agent import AnalysisAgent
from agents.monitoring_agent import MonitoringAgent
from agents.orchestrator import Orchestrator
from agents.recommendation_agent import RecommendationAgent


def sample_reading(**overrides):
    reading = {
        "classroom_id": 101,
        "timestamp": "2026-12-02T09:00:00+00:00",
        "occupancy": 0,
        "capacity": 40,
        "pir_motion": False,
        "co2_ppm": 438,
        "temperature_c": 32.4,
        "energy_kwh": 2.18,
        "devices": {"lights": True, "fans": True, "ac": True},
    }
    reading.update(overrides)
    return reading


class AgentTests(unittest.TestCase):
    def test_monitoring_agent_returns_validated_record_and_alerts(self):
        result = MonitoringAgent().run(sample_reading(co2_ppm=1250))
        self.assertEqual(result["status"], "alert")
        self.assertEqual(result["reading"]["classroom_id"], 101)
        self.assertEqual(result["alerts"][0]["code"], "high_co2")

    def test_analysis_agent_flags_empty_room_energy_waste(self):
        result = AnalysisAgent().run(sample_reading())
        self.assertEqual(result["status"], "attention")
        self.assertIn("empty_room_energy_waste", result["issues"])
        self.assertIn("high_temperature", result["issues"])

    def test_recommendation_agent_returns_actions_without_executing_them(self):
        analysis = AnalysisAgent().run(sample_reading())
        result = RecommendationAgent().run(analysis)
        actions = [item["action"] for item in result["recommendations"]]
        self.assertEqual(actions, ["turn_off_lights", "turn_off_fans", "turn_off_ac", "check_cooling"])

    def test_each_agent_can_be_called_independently(self):
        reading = sample_reading(
            occupancy=18,
            pir_motion=True,
            temperature_c=25,
            energy_kwh=0.7,
            devices={"lights": True, "fans": False, "ac": False},
        )
        self.assertEqual(MonitoringAgent()(reading)["status"], "normal")
        self.assertEqual(AnalysisAgent()(reading)["status"], "normal")
        self.assertEqual(
            RecommendationAgent()({"classroom_id": 101, "issues": [], "metrics": {}})["recommendations"][0]["action"],
            "no_action",
        )

    def test_orchestrator_runs_agents_in_sequence_with_predictable_result(self):
        orchestrator = Orchestrator()
        first = orchestrator.run_sample()
        second = orchestrator.run_sample()
        self.assertEqual(first, second)
        self.assertEqual(first["agent_sequence"], ["monitoring", "analysis", "recommendation"])
        self.assertEqual(first["classroom_id"], 101)
        self.assertIn("empty_room_energy_waste", first["analysis"]["issues"])

    def test_orchestrator_passes_results_between_injected_agents_in_order(self):
        calls = []

        class MonitoringStub:
            def run(self, reading):
                calls.append("monitoring")
                return {"classroom_id": reading["classroom_id"], "reading": reading}

        class AnalysisStub:
            def run(self, reading):
                calls.append("analysis")
                self.received = reading
                return {"classroom_id": reading["classroom_id"], "issues": [], "metrics": {}}

        class RecommendationStub:
            def run(self, analysis):
                calls.append("recommendation")
                self.received = analysis
                return {"classroom_id": analysis["classroom_id"], "recommendations": []}

        reading = sample_reading()
        orchestrator = Orchestrator(MonitoringStub(), AnalysisStub(), RecommendationStub())
        result = orchestrator.run(reading)
        self.assertEqual(calls, ["monitoring", "analysis", "recommendation"])
        self.assertIs(orchestrator.analysis_agent.received, reading)
        self.assertIs(orchestrator.recommendation_agent.received, result["analysis"])

    def test_invalid_sensor_input_is_rejected(self):
        reading = sample_reading()
        del reading["timestamp"]
        with self.assertRaisesRegex(ValueError, "Missing sensor fields"):
            MonitoringAgent().run(reading)


if __name__ == "__main__":
    unittest.main()

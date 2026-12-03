"""Run the three rule-based agents in a documented sequence."""

from agents.analysis_agent import AnalysisAgent
from agents.monitoring_agent import MonitoringAgent
from agents.recommendation_agent import RecommendationAgent


class Orchestrator:
    """Pass the validated record to analysis, then analysis to recommendations."""

    def __init__(
        self,
        monitoring_agent: MonitoringAgent | None = None,
        analysis_agent: AnalysisAgent | None = None,
        recommendation_agent: RecommendationAgent | None = None,
    ) -> None:
        self.monitoring_agent = monitoring_agent or MonitoringAgent()
        self.analysis_agent = analysis_agent or AnalysisAgent()
        self.recommendation_agent = recommendation_agent or RecommendationAgent()

    def run(self, sensor_reading: dict) -> dict:
        monitoring = self.monitoring_agent.run(sensor_reading)
        analysis = self.analysis_agent.run(monitoring["reading"])
        recommendation = self.recommendation_agent.run(analysis)
        return {
            "classroom_id": monitoring["classroom_id"],
            "reading": monitoring["reading"],
            "monitoring": monitoring,
            "analysis": analysis,
            "recommendation": recommendation,
            "agent_sequence": ["monitoring", "analysis", "recommendation"],
        }

    def run_sample(self) -> dict:
        """Run the workflow on one documented, deterministic example."""
        return self.run(
            {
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
        )

    __call__ = run

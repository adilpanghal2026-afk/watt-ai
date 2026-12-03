"""Turn analysis findings into non-executing recommended actions."""


class RecommendationAgent:
    """Produces advice only; it never switches classroom equipment."""

    def run(self, analysis_result: dict) -> dict:
        issues = set(analysis_result.get("issues", []))
        metrics = analysis_result.get("metrics", {})
        recommendations = []

        if "empty_room_energy_waste" in issues:
            for device in metrics.get("active_devices", []):
                recommendations.append(
                    {"action": f"turn_off_{device}", "reason": "Room is empty while the device is on."}
                )
        if "high_co2" in issues:
            recommendations.append(
                {"action": "increase_ventilation", "reason": "CO2 is above the 1000 ppm guideline."}
            )
        if "high_temperature" in issues:
            recommendations.append(
                {"action": "check_cooling", "reason": "Temperature is above 30 °C."}
            )
        if "high_energy_use" in issues and "empty_room_energy_waste" not in issues:
            recommendations.append(
                {"action": "review_energy_use", "reason": "Energy use is high for an occupied room."}
            )
        if not recommendations:
            recommendations.append({"action": "no_action", "reason": "No Day 1 rule was triggered."})

        return {
            "classroom_id": analysis_result.get("classroom_id"),
            "recommendations": recommendations,
        }

    __call__ = run

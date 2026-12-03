class EvaluationAgent:
    """Records estimated before/after savings for approved simulated actions."""

    name = "Evaluation Agent"

    def __init__(self, database):
        self.database = database

    def record(self, action, before_kwh, estimated_after_kwh):
        saved = max(0.0, float(before_kwh) - float(estimated_after_kwh))
        finished = self.database.finish_action(
            action["id"],
            "approved",
            f"Applied to the simulation. Estimated savings for this interval: {saved:.2f} kWh.",
            before_kwh=before_kwh,
            after_kwh=estimated_after_kwh,
        )
        return {**finished, "estimated_saved_kwh": round(saved, 2)}

    def summary(self, room_id):
        evaluations = self.database.recent_evaluations(room_id)
        saved = sum(item["estimated_saved_kwh"] for item in evaluations)
        before = sum(item["before_kwh"] for item in evaluations)
        return {
            "estimated_savings_kwh": round(saved, 2),
            "estimated_savings_percent": round(saved / before * 100, 1) if before else 0,
            "evaluations": evaluations,
        }

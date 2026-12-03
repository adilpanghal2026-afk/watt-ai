from collections import Counter


class LearningAgent:
    """Uses prior human decisions to avoid repeatedly proposing rejected controls."""

    name = "Learning Agent"

    def learn(self, past_actions):
        recent = past_actions[:20]
        human_rejections = [
            action for action in recent
            if action["status"] == "rejected"
            and (action.get("result") or "").startswith("Rejected by a person.")
        ]
        rejected = Counter(action["device"] for action in human_rejections)
        suppressed = sorted(device for device, count in rejected.items() if count >= 2)
        approved = sum(action["status"] == "approved" for action in recent)
        rejected_count = len(human_rejections)
        if suppressed:
            note = "Recent rejections are reducing repeated suggestions for " + ", ".join(suppressed) + "."
        elif approved:
            note = f"The history includes {approved} approved simulated action(s); safety decisions still require human approval."
        else:
            note = "Collecting approval and rejection history; no automatic device actions are taken."
        return {
            "recent_decisions": approved + rejected_count,
            "approved_actions": approved,
            "rejected_actions": rejected_count,
            "suppressed_devices": suppressed,
            "note": note,
        }

"""Flask API for the WATT AI simulated classroom optimization prototype."""

import os
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

from agents.action_agent import ActionAgent, SafetyBlocked
from agents.analysis_agent import AnalysisAgent
from agents.evaluation_agent import EvaluationAgent
from agents.learning_agent import LearningAgent
from agents.monitoring_agent import MonitoringAgent
from agents.occupancy_agent import OccupancyAgent
from agents.planning_agent import PlanningAgent
from database import Database
from orchestrator import WATTOrchestrator
from sensors import SensorSimulator


def create_app(database_path=None):
    app = Flask(__name__)
    CORS(app)

    db_path = database_path or os.environ.get(
        "WATT_AI_DB", str(Path(__file__).parent / "data" / "watt_ai.sqlite3")
    )
    database = Database(db_path)
    sensor_simulator = SensorSimulator()
    monitoring = MonitoringAgent(database, sensor_simulator)
    occupancy = OccupancyAgent()
    detection = AnalysisAgent()
    planning = PlanningAgent()
    evaluation = EvaluationAgent(database)
    learning = LearningAgent()
    action = ActionAgent(database, sensor_simulator, evaluation)
    orchestrator = WATTOrchestrator(
        database,
        monitoring,
        occupancy,
        detection,
        planning,
        action,
        evaluation,
        learning,
    )
    app.extensions["watt_database"] = database
    app.extensions["watt_orchestrator"] = orchestrator

    @app.get("/")
    def home():
        return jsonify({"message": "WATT AI API is running", "mode": "simulated"})

    @app.get("/api/classrooms")
    def classrooms():
        return jsonify({"classrooms": database.list_classrooms()})

    @app.get("/api/dashboard")
    def dashboard():
        room_id = request.args.get("room_id", "CLASSROOM_204")
        return jsonify(orchestrator.run_cycle(room_id))

    @app.post("/api/scenario")
    def set_scenario():
        body = request.get_json(silent=True) or {}
        room_id = body.get("room_id", "CLASSROOM_204")
        scenario = body.get("scenario")
        if not isinstance(scenario, str):
            return jsonify({"error": "A scenario is required."}), 400
        try:
            database.set_scenario(room_id, scenario)
            return jsonify(orchestrator.run_cycle(room_id))
        except KeyError as error:
            return jsonify({"error": str(error)}), 404
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    @app.patch("/api/rooms/<room_id>/devices")
    def manual_device_override(room_id):
        body = request.get_json(silent=True) or {}
        device = body.get("device")
        is_on = body.get("is_on")
        setpoint = body.get("setpoint_c")
        if device not in {"lights", "fans", "ac"}:
            return jsonify({"error": "Device must be lights, fans or ac."}), 400
        if is_on is not None and not isinstance(is_on, bool):
            return jsonify({"error": "is_on must be a boolean."}), 400
        if setpoint is not None:
            try:
                setpoint = float(setpoint)
            except (TypeError, ValueError):
                return jsonify({"error": "AC setpoint must be a number between 18 and 30°C."}), 400
            if device != "ac" or not 18 <= setpoint <= 30:
                return jsonify({"error": "Only the AC supports a setpoint between 18 and 30°C."}), 400
        if is_on is None and setpoint is None:
            return jsonify({"error": "Provide is_on or setpoint_c."}), 400
        try:
            database.update_device(room_id, device, is_on=is_on, setpoint_c=setpoint)
            database.log_event(
                f"manual-{room_id}",
                room_id,
                "Manual Override",
                "complete",
                f"A person changed the simulated {device} control.",
            )
            return jsonify(orchestrator.run_cycle(room_id))
        except KeyError as error:
            return jsonify({"error": str(error)}), 404
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    @app.post("/api/actions/<int:action_id>/decision")
    def decide_action(action_id):
        body = request.get_json(silent=True) or {}
        decision = body.get("decision")
        try:
            result = action.decide(action_id, decision)
            dashboard_data = orchestrator.run_cycle(result["room_id"])
            return jsonify({"action": result, "dashboard": dashboard_data})
        except KeyError as error:
            return jsonify({"error": str(error)}), 404
        except SafetyBlocked as error:
            return jsonify({"error": str(error)}), 409
        except ValueError as error:
            return jsonify({"error": str(error)}), 409

    @app.errorhandler(KeyError)
    def unknown_room(error):
        return jsonify({"error": str(error)}), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

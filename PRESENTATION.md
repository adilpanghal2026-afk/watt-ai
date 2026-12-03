# WATT AI — Demo and presentation notes

## One-minute project explanation

WATT AI is a classroom energy optimization prototype. It uses simulated occupancy, motion, temperature, CO₂ and device readings to detect likely energy waste. Seven small agents pass their results through a central orchestrator. The planner can suggest a device change, but the Action Agent waits for a person's approval and checks the latest occupancy before applying it to the simulation. The Evaluation Agent records a modelled before/after estimate, and the dashboard keeps the readings and decisions visible.

## Architecture

The integrated React/Vite dashboard calls a Flask API. The API passes a room through the orchestrator, which reads the simulator and SQLite store, then calls the agents. The API returns one dashboard snapshot containing current readings, pending plans, agent events, charts and reports. The browser refreshes the snapshot every five seconds. A separate Streamlit starter dashboard is in `dashboard/`; it uses temporary sample data and the four chart placeholders while Member 1 begins the blueprint-based UI.

| Agent | Input | Work | Output |
| --- | --- | --- | --- |
| Monitoring | Selected classroom and device states | Generates one simulated sensor sample and saves it | Occupancy, PIR, CO₂, temperature, energy and device snapshot |
| Occupancy | Headcount, PIR reading and capacity | Bounds the count and decides whether the room is occupied | People count, utilization and occupied state |
| Detection | Sensor snapshot | Applies explainable rules for empty-room waste and high use | Finding, severity and explanation |
| Planning | Finding, device state and learning history | Creates only relevant device recommendations | Pending plan candidates |
| Action | Candidate and a person's approve/reject decision | Rejects without changes or checks safety and updates simulated state | Decision status and result |
| Evaluation | Approved action and estimated use before/after | Records estimated interval savings | Before/after comparison and cumulative estimate |
| Learning | Recent action decisions | Counts explicit approvals/rejections and suppresses repeatedly rejected device suggestions | Decision summary and planning context |

## Five-minute demo talk track

### 0:00 — Introduce the problem

“A classroom can be empty while lights, fans or air conditioning keep using power. WATT AI demonstrates how a team of agents could identify that pattern and suggest a response. This version is a software simulation, so it does not read real sensors or control physical devices.”

### 0:40 — Show the empty-room waste scenario

Select **Classroom 204** and **Empty room · devices on**. Point out the zero occupancy, high energy reading, severity alert and the agents that produced the result. Explain that each reading is stored in SQLite and the chart updates as new samples arrive.

### 1:40 — Demonstrate the approval gate

Choose one item in **Human approval queue**. Reject one recommendation and show that the simulated device stays on. Approve a second recommendation and show its status change, the device state change and the safety check against the latest occupancy reading.

### 2:40 — Explain evaluation and learning

Show the estimated before/after chart, savings summary, optimization history and agent activity. Explain that savings are modelled from simulated loads. Show that the Learning Agent records prior decisions and avoids repeating a device suggestion after repeated human rejections.

### 3:30 — Show another scenario

Select **Classroom 302** and **High energy use**. The room is occupied and the AC has a low target setting, so the planner may suggest moving the simulated target to 26°C. Review and approve or reject it. Then show the device-use and occupancy history charts.

### 4:30 — Close with reports and limits

Download the sensor CSV and decisions CSV. Close by stating that the prototype has scenario-based data, explainable agent rules, human approval and a persistent history. Real sensors, device integrations and measured energy savings are future work.

## Testing and integration

Run from `backend`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite checks sensor scenarios, agent rules, data persistence, room and scenario selection, action approval/rejection, occupancy safety, manual override validation, historical reports and API errors. Build the dashboard from `frontend` with `npm run build`.

**Latest verification:** 14 backend tests passed. `npm run build` completed successfully. Vite reports a non-blocking warning that the minified JavaScript bundle exceeds 500 kB.

## Limitations and future scope

- Sensor values and device power loads are simulated; no physical sensor or controller is connected.
- Savings are estimates from the prototype's load model, not meter readings or verified savings.
- Decisions use transparent thresholds; there is no external LLM, predictive model or learned policy.
- SQLite is suitable for the local demo, not concurrent deployment at building scale.
- Future work could add real sensor adapters, authenticated user roles, a production database, calibrated load models, scheduling and additional scenario tests.

## Likely judge questions

**Is this connected to real classroom hardware?**  
No. It is a software prototype with simulated sensors and simulated device controls. The dashboard labels those values clearly.

**Where is the agentic workflow?**  
The orchestrator passes sensor data through occupancy assessment, detection, planning, a human approval gate, simulated action and evaluation. The Learning Agent uses decision history to adjust later suggestions.

**Can an agent turn devices off by itself?**  
No. Recommendations stay pending until a person approves them. Before an approved off command runs, the Action Agent checks the latest occupancy. It blocks the action if the room is occupied.

**How do you calculate savings?**  
The simulator estimates energy from device states, occupancy and the AC setpoint. Evaluation compares the model's interval estimate before and after an approved change. It is not presented as real measured savings.

**Why use simple rules instead of an LLM?**  
Threshold rules are explainable, predictable and work without a paid model API. An LLM could later help phrase recommendations, while deterministic safety checks remain in control.

**What happens when a plan is rejected?**  
The device state remains unchanged and the rejection is saved. Repeated human rejections for a device reduce repeated recommendations for that device.

**How is history stored?**  
SQLite stores classroom configuration, sensor readings, simulated device state, agent events, decisions and evaluation estimates. The dashboard exports sensor and decision reports as CSV.

**What would be needed for a real deployment?**  
Hardware adapters, calibrated sensor and device data, authentication and authorization, a production database, operational monitoring, and validation of safety and energy estimates with the building team.

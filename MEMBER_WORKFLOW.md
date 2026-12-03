# WATT AI — Member-wise implementation

This workspace contains the original integrated prototype and a separate, independently testable Day 1 implementation matching the December 2 four-member briefing. The integrated application uses **React + Vite** and **Flask + SQLite**. The Day 1 Streamlit dashboard, canonical 101–110 sensor simulator, two-table SQLite layer, three rule-based agents and independent tests are implemented at the root-level paths below. Keep the two data interfaces distinct until the team approves an adapter or migration.

## Responsibility map

| Member | Responsibility | Project files and delivered workflow |
| --- | --- | --- |
| 1 — Frontend | Dashboard and UI | `dashboard/app.py`, `dashboard/components.py`, `dashboard/charts.py`: six simple Streamlit sections, temporary sample data and four planned chart placeholders. The integrated React dashboard remains in `frontend/src/App.jsx` and `frontend/src/styles.css`. |
| 2 — Agents | Agent foundations and orchestration | Day 1 modules in `agents/`: Monitoring, Analysis, Recommendation and `Orchestrator`; each agent is callable on its own and works only with the shared record/result shapes. The older integrated seven-agent workflow remains in `backend/agents/` and `backend/orchestrator.py`; it still records approvals and events. |
| 3 — Sensors and database | Simulator, contract and persistence | Day 1 modules in `sensors/simulator.py`, `shared/data_contract.py` and `database/`: ten classrooms, five-second batches and the `classrooms` / `sensor_readings` tables. The original prototype remains in `backend/sensors.py` and `backend/database.py`, with a different schema and four older room IDs. No physical sensor or device is used. |
| 4 — QA and integration | Independent tests, handoffs and demo | Day 1 independent tests are in `tests/test_agents.py`, `tests/test_sensors.py` and `tests/test_database.py`; `INTEGRATION_CHECKLIST.md` lists interfaces, expected results and the remaining blueprint/schema check. Existing integrated API tests remain in `backend/tests/test_workflow.py`. Demo steps and judge notes are in `PRESENTATION.md`. |

## Day 1 shared interface

`DATA_CONTRACT.md` defines the canonical sensor dictionary and `shared/data_contract.py` validates it. The approved blueprint was not present in the workspace, so the documented shape is an explicit, minimal inference from the briefing and must be compared with that blueprint before later integration. The older React/Flask prototype uses room IDs 204, 205, 301 and 302 and fields such as `room_id`, `temperature` and `energy`; it does not yet consume this Day 1 contract. See `INTEGRATION_CHECKLIST.md` for exact component handoffs and run commands.

## Agent cycle

```mermaid
flowchart LR
    S[Simulated sensors] --> M[Monitoring]
    M --> O[Occupancy]
    O --> D[Detection]
    D --> P[Planning]
    L[Learning from past decisions] --> P
    P --> H{Human decision}
    H -->|Approve| A[Simulated action]
    H -->|Reject| R[Record rejection]
    A --> E[Estimate before and after use]
    E --> L
    R --> L
    M --> DB[(SQLite history)]
    A --> DB
    E --> DB
    DB --> UI[React dashboard and reports]
```

## Run the prototype

To run Member 1's standalone Streamlit starter dashboard from the project folder:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

It uses sample data and does not require the API. The buttons only change the displayed sample decision status.

From the project folder, open two PowerShell terminals.

Terminal 1 — Flask API:

```powershell
cd backend
.\venv\Scripts\python.exe app.py
```

Terminal 2 — React dashboard:

```powershell
cd frontend
npm run dev
```

Open the Vite URL shown in Terminal 2. The API uses `http://127.0.0.1:5000`; set `VITE_API_URL` in `frontend/.env` if the API runs elsewhere.

## Suggested end-to-end demo

1. Select **Classroom 204 · Empty room, devices left on**. Show the high-severity alert and the three pending recommendations.
2. Reject one plan and confirm its simulated device stays on. Approve another and show that only the simulation changes.
3. Show the estimated before/after comparison and the savings summary. Explain that these are model estimates, not measured savings.
4. Select **Classroom 302 · High energy use**. Review the proposed AC target adjustment, then approve or reject it.
5. Try a manual device override, switch to **Empty room · devices off**, and show the historical readings or download the CSV report.
6. Point out the activity log, which records the seven agents and the human decision.

## Member 4 test command

From the project folder:

```powershell
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

## API contract

- `GET /api/classrooms` — classroom choices.
- `GET /api/dashboard?room_id=CLASSROOM_204` — generates and stores one sensor sample, runs the agents, and returns the dashboard snapshot, active recommendations, trend data, agent events and reports.
- `POST /api/scenario` with `room_id` and `scenario` — changes the selected simulation and resets its simulated devices. Pending plans from the previous scenario expire.
- `PATCH /api/rooms/<room_id>/devices` with `device` plus `is_on`, or an AC `setpoint_c` — applies a person-requested simulated manual override.
- `POST /api/actions/<id>/decision` with `decision: approve|reject` — records a human decision. Approval runs a safety check against the latest occupancy reading before changing simulated state.

## Prototype limits

All sensors, device states and savings are simulated. The dashboard does not control real hardware. Human approval is required for agent plans. History and decisions persist in `backend/data/watt_ai.sqlite3`; set `WATT_AI_DB` to use a different SQLite file.

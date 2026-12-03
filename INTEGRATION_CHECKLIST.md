# WATT-AI Day 1 integration checklist

## Shared data contract

- [x] Contract fields, types, meanings and a JSON example are documented in `DATA_CONTRACT.md`.
- [x] `shared/data_contract.py` validates and normalizes records before agents or SQLite use them.
- [ ] Compare this inferred contract with the approved blueprint before connecting components. The blueprint file was not present in the workspace when Day 1 code was added.

## Component interfaces

| From | To | Day 1 interface |
| --- | --- | --- |
| Sensor simulator | Agents | `SensorSimulator.generate_all()` returns ten dictionaries following `DATA_CONTRACT.md`. |
| Sensor simulator | SQLite | `Database.insert_reading(record)` validates and stores one record. |
| SQLite | Dashboard or agents | `Database.get_readings(...)` / `get_latest_readings()` return the canonical record dictionaries. |
| Monitoring agent | Analysis agent | Monitoring returns `{reading, alerts, status}`; orchestrator passes the validated `reading`. |
| Analysis agent | Recommendation agent | Analysis returns `{classroom_id, issues, metrics, status}`; orchestrator passes this result to recommendation. |
| Orchestrator | Caller | `Orchestrator.run(record)` returns `reading`, all three agent outputs, and `agent_sequence`. |
| Streamlit dashboard | Data source | Day 1 dashboard remains independent and uses temporary sample data; database wiring is deferred. |

## Integration checks

- [x] Sensor IDs are the integers 101–110 in the Day 1 contract.
- [x] Simulator generates all ten records as a batch, then waits five seconds by default before the next batch.
- [x] SQLite contains two application tables: `classrooms` and `sensor_readings`; all ten classrooms are seeded.
- [x] Agents accept the shared record without importing the dashboard or database.
- [x] Orchestrator calls Monitoring → Analysis → Recommendation with explicit result handoffs.
- [x] Dashboard acceptance was checked separately: six sections, four chart areas, sample data, and no database requirement.
- [ ] Existing prototype backend uses rooms 204, 205, 301 and 302, with older names such as `room_id`, `temperature`, and `energy`. It needs a deliberate adapter or migration before it can consume the 101–110 Day 1 contract.

## Run and expected results

From the repository root on Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_agents -v
.\.venv\Scripts\python.exe -m unittest tests.test_sensors -v
.\.venv\Scripts\python.exe -m unittest tests.test_database -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Each component test module can run by itself. Expected results: all tests pass; the simulator produces ten valid readings per cycle and stores them; the database seeds ten classrooms and round-trips readings; each agent returns a stable result; and the orchestrator reports the three-agent sequence.

To launch the dashboard or save one simulator batch:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard\app.py
.\.venv\Scripts\python.exe -m sensors.simulator --once --database database\watt_ai.sqlite3
```

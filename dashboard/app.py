"""Basic WATT AI Streamlit dashboard for Member 1's first deliverable."""

import pandas as pd
import streamlit as st

from charts import render_chart_placeholders
from components import (
    render_agent_activity,
    render_alert,
    render_device_status,
    render_metric,
    render_recommendations,
    render_section_heading,
)


st.set_page_config(
    page_title="WATT AI · Classroom Dashboard",
    page_icon="⚡",
    layout="wide",
)


# Temporary display data. Replace this mapping with Member 3's simulator output
# after the agreed classroom and sensor data contract is available.
SAMPLE_DATA = {
    "Classroom 204": {
        "room_id": "CLASSROOM_204",
        "capacity": 40,
        "occupancy": 0,
        "pir_motion": False,
        "temperature_c": 32.4,
        "co2_ppm": 438,
        "energy_kwh": 5.18,
        "severity": "High",
        "devices": [
            {"name": "Lights", "on": True, "detail": "Left on while the room is empty"},
            {"name": "Fans", "on": True, "detail": "Simulated device state"},
            {"name": "Air conditioning", "on": True, "detail": "Target: 20°C"},
        ],
        "alert": {
            "severity": "high",
            "title": "Possible energy wastage",
            "message": "The classroom is empty while devices are still using energy.",
        },
        "agent_activity": [
            {"agent": "Monitoring Agent", "status": "Complete", "summary": "Stored a sample sensor reading."},
            {"agent": "Occupancy Agent", "status": "Complete", "summary": "Room appears empty (0 of 40 people)."},
            {"agent": "Detection Agent", "status": "Alert", "summary": "Device use detected in an empty room."},
            {"agent": "Planning Agent", "status": "Waiting", "summary": "Prepared suggestions for human review."},
        ],
        "recommendations": [
            {"title": "Turn off lights", "reason": "The room is empty; review before applying."},
            {"title": "Turn off fans", "reason": "The room is empty; review before applying."},
            {"title": "Turn off air conditioning", "reason": "The room is empty; review before applying."},
        ],
        "estimated_savings_kwh": 0.0,
        "average_energy_kwh": 4.82,
        "history": [
            {"time": "09:00", "occupancy": 18, "temperature_c": 27.2, "energy_kwh": 3.4},
            {"time": "09:05", "occupancy": 22, "temperature_c": 28.1, "energy_kwh": 3.8},
            {"time": "09:10", "occupancy": 0, "temperature_c": 30.8, "energy_kwh": 5.0},
            {"time": "09:15", "occupancy": 0, "temperature_c": 32.4, "energy_kwh": 5.18},
        ],
    },
    "Classroom 205": {
        "room_id": "CLASSROOM_205",
        "capacity": 36,
        "occupancy": 24,
        "pir_motion": True,
        "temperature_c": 26.8,
        "co2_ppm": 702,
        "energy_kwh": 3.26,
        "severity": "Low",
        "devices": [
            {"name": "Lights", "on": True, "detail": "In use"},
            {"name": "Fans", "on": True, "detail": "In use"},
            {"name": "Air conditioning", "on": True, "detail": "Target: 26°C"},
        ],
        "alert": {
            "severity": "info",
            "title": "No active energy alert",
            "message": "Current sample is within the prototype's expected range.",
        },
        "agent_activity": [
            {"agent": "Monitoring Agent", "status": "Complete", "summary": "Stored a sample sensor reading."},
            {"agent": "Occupancy Agent", "status": "Complete", "summary": "Room appears occupied (24 of 36 people)."},
            {"agent": "Detection Agent", "status": "Complete", "summary": "No unusual energy pattern detected."},
            {"agent": "Planning Agent", "status": "Complete", "summary": "No device action suggested."},
        ],
        "recommendations": [],
        "estimated_savings_kwh": 1.42,
        "average_energy_kwh": 3.05,
        "history": [
            {"time": "09:00", "occupancy": 20, "temperature_c": 25.4, "energy_kwh": 2.9},
            {"time": "09:05", "occupancy": 26, "temperature_c": 26.1, "energy_kwh": 3.1},
            {"time": "09:10", "occupancy": 23, "temperature_c": 26.5, "energy_kwh": 3.0},
            {"time": "09:15", "occupancy": 24, "temperature_c": 26.8, "energy_kwh": 3.26},
        ],
    },
    "Classroom 301": {
        "room_id": "CLASSROOM_301",
        "capacity": 32,
        "occupancy": 0,
        "pir_motion": False,
        "temperature_c": 24.1,
        "co2_ppm": 421,
        "energy_kwh": 0.26,
        "severity": "Low",
        "devices": [
            {"name": "Lights", "on": False, "detail": "Off"},
            {"name": "Fans", "on": False, "detail": "Off"},
            {"name": "Air conditioning", "on": False, "detail": "Off"},
        ],
        "alert": {
            "severity": "info",
            "title": "Room is empty and devices are off",
            "message": "No energy action is currently needed in this sample.",
        },
        "agent_activity": [
            {"agent": "Monitoring Agent", "status": "Complete", "summary": "Stored a sample sensor reading."},
            {"agent": "Occupancy Agent", "status": "Complete", "summary": "Room appears empty (0 of 32 people)."},
            {"agent": "Detection Agent", "status": "Complete", "summary": "Device states are off while the room is empty."},
            {"agent": "Planning Agent", "status": "Complete", "summary": "No device action suggested."},
        ],
        "recommendations": [],
        "estimated_savings_kwh": 0.0,
        "average_energy_kwh": 0.31,
        "history": [
            {"time": "09:00", "occupancy": 0, "temperature_c": 24.4, "energy_kwh": 0.30},
            {"time": "09:05", "occupancy": 0, "temperature_c": 24.3, "energy_kwh": 0.28},
            {"time": "09:10", "occupancy": 0, "temperature_c": 24.2, "energy_kwh": 0.31},
            {"time": "09:15", "occupancy": 0, "temperature_c": 24.1, "energy_kwh": 0.26},
        ],
    },
}


with st.sidebar:
    st.title("⚡ WATT AI")
    st.caption("Classroom energy dashboard")
    selected_room = st.selectbox("Select classroom", list(SAMPLE_DATA))
    st.divider()
    st.caption("Temporary sample data · no physical sensors or devices connected")

data = SAMPLE_DATA[selected_room]

st.title("WATT AI Dashboard")
st.caption(
    f"{data['room_id']} · Agentic AI for classroom energy optimization · Sample data"
)


# 1. Overview
render_section_heading(1, "Overview", "Quick view of energy, occupancy and room conditions.")
overview_columns = st.columns(4)
with overview_columns[0]:
    render_metric("Energy consumption", f"{data['energy_kwh']:.2f} kWh", "Temporary sample reading")
with overview_columns[1]:
    render_metric("Occupancy", f"{data['occupancy']} / {data['capacity']}", "Simulated people count")
with overview_columns[2]:
    render_metric("Temperature", f"{data['temperature_c']:.1f}°C", "Sample classroom temperature")
with overview_columns[3]:
    render_metric("Alert severity", data["severity"], "Based on the sample scenario")

st.divider()

# 2. Classroom monitoring
render_section_heading(2, "Classroom Monitoring", "Current sample readings from the classroom sensors.")
sensor_columns = st.columns(4)
with sensor_columns[0]:
    render_metric("PIR motion", "Detected" if data["pir_motion"] else "No motion")
with sensor_columns[1]:
    render_metric("CO₂", f"{data['co2_ppm']} ppm")
with sensor_columns[2]:
    render_metric("Room use", "Occupied" if data["occupancy"] else "Empty")
with sensor_columns[3]:
    render_metric("Capacity", f"{data['capacity']} people")

st.divider()

# 3. Device status
render_section_heading(3, "Device Status", "Sample states for classroom lights, fans and air conditioning.")
render_device_status(data["devices"])

st.divider()

# 4. Alerts and agent activity
render_section_heading(4, "Alerts and Agent Activity", "Detection results and the latest sample agent steps.")
alert_column, activity_column = st.columns([1, 1.5])
with alert_column:
    st.markdown("**Energy alerts**")
    render_alert(data["alert"])
with activity_column:
    st.markdown("**Agent activity**")
    render_agent_activity(data["agent_activity"])

st.divider()

# 5. Recommendations and approval
render_section_heading(5, "Recommendations and Approval", "Review each suggestion. These sample buttons only change the local demo status.")
if data["recommendations"]:
    render_recommendations(data["recommendations"], data["room_id"])
else:
    st.success("No pending action in this sample scenario.")

st.divider()

# 6. Analytics and historical reports
render_section_heading(6, "Energy Analytics and Historical Reports", "Chart slots are ready for Member 3's sensor history and Member 4's visualizations.")
analytics_columns = st.columns(3)
with analytics_columns[0]:
    render_metric("Average sample use", f"{data['average_energy_kwh']:.2f} kWh")
with analytics_columns[1]:
    render_metric("Estimated savings", f"{data['estimated_savings_kwh']:.2f} kWh", "Sample estimate, not measured savings")
with analytics_columns[2]:
    render_metric("Samples shown", len(data["history"]), "Temporary sample history")

render_chart_placeholders()

history_frame = pd.DataFrame(data["history"])
history_frame = history_frame.rename(
    columns={
        "time": "Time",
        "occupancy": "Occupancy (people)",
        "temperature_c": "Temperature (°C)",
        "energy_kwh": "Energy (kWh)",
    }
)
st.markdown("**Historical sample readings**")
st.dataframe(history_frame, width="stretch", hide_index=True)

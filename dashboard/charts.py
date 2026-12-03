"""Placeholders for the four charts planned in the WATT AI blueprint."""

import streamlit as st


PLANNED_CHARTS = (
    (
        "Energy consumption over time",
        "Trend of classroom electricity use across sensor readings.",
    ),
    (
        "Before-and-after energy use",
        "Compare estimated consumption before and after an approved plan.",
    ),
    (
        "Energy consumption by device",
        "Break down electricity use across lights, fans and AC.",
    ),
    (
        "Occupancy history",
        "Compare classroom occupancy with energy use over time.",
    ),
)


def render_chart_placeholders():
    """Render readable chart slots while Member 3's data contract is pending."""
    first_row = st.columns(2)
    second_row = st.columns(2)
    for column, chart in zip(first_row + second_row, PLANNED_CHARTS):
        with column:
            with st.container(border=True):
                st.markdown(f"**{chart[0]}**")
                st.caption(chart[1])
                st.info("Chart placeholder — connect simulator history when available.")

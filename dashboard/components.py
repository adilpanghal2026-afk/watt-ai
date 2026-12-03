"""Small reusable Streamlit components for the Member 1 dashboard."""

import streamlit as st


def render_section_heading(number, title, description=None):
    st.subheader(f"{number}. {title}")
    if description:
        st.caption(description)


def render_metric(label, value, help_text=None, delta=None):
    st.metric(label, value, delta=delta, help=help_text)


def render_device_status(devices):
    columns = st.columns(len(devices))
    for column, device in zip(columns, devices):
        with column:
            state = "On" if device["on"] else "Off"
            icon = "🟢" if device["on"] else "⚪"
            st.markdown(f"**{device['name']}**")
            st.write(f"{icon} {state}")
            if device.get("detail"):
                st.caption(device["detail"])


def render_alert(alert):
    message = f"**{alert['title']}**  \n{alert['message']}"
    severity = alert.get("severity", "info").lower()
    if severity == "high":
        st.error(message)
    elif severity == "medium":
        st.warning(message)
    else:
        st.info(message)


def render_agent_activity(events):
    for event in events:
        status_icon = {"Complete": "✅", "Waiting": "⏳", "Alert": "⚠️"}.get(
            event["status"], "•"
        )
        st.markdown(f"{status_icon} **{event['agent']}** — {event['summary']}")


def render_recommendations(recommendations, key_prefix):
    """Keep approval controls local to the sample dashboard until API wiring."""
    for index, recommendation in enumerate(recommendations):
        state_key = f"{key_prefix}-recommendation-{index}"
        current_state = st.session_state.get(state_key, "Pending")
        left, approve_column, reject_column = st.columns([5, 1, 1])
        with left:
            st.markdown(f"**{recommendation['title']}**  \n{recommendation['reason']}")
            st.caption(f"Status: {current_state} · sample-only control")
        with approve_column:
            if st.button(
                "Approve",
                key=f"{state_key}-approve",
                disabled=current_state != "Pending",
                width="stretch",
            ):
                st.session_state[state_key] = "Approved (sample)"
                st.rerun()
        with reject_column:
            if st.button(
                "Reject",
                key=f"{state_key}-reject",
                disabled=current_state != "Pending",
                width="stretch",
            ):
                st.session_state[state_key] = "Rejected (sample)"
                st.rerun()
        st.divider()

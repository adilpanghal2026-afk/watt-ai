import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:5000"
).replace(/\/+$/, "");
const POLL_INTERVAL_MS = 5000;

async function apiRequest(path, options) {
  const response = await fetch(API_BASE_URL + path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}

function timeLabel(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function MetricIcon({ name }) {
  const icons = {
    occupancy: <><circle cx="12" cy="8" r="3.2" /><path d="M5.8 19c.4-3.1 2.6-5 6.2-5s5.8 1.9 6.2 5" /></>,
    temperature: <><path d="M14 14.8V5.5a2.5 2.5 0 0 0-5 0v9.3a4.2 4.2 0 1 0 5 0Z" /><path d="M11.5 11.5v6" /></>,
    energy: <path d="m13.2 2.8-8 11h6l-.7 7.4 8.3-11.3h-6.1l.5-7.1Z" />,
    co2: <><path d="M4 15.5a3 3 0 0 1 .2-6 4.5 4.5 0 0 1 8.6-1.2A3.5 3.5 0 1 1 17 15.5H4Z" /><path d="M8 19h8" /></>,
  };
  return <span className="metric-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{icons[name]}</svg></span>;
}

function MetricCard({ name, label, value, unit, note, tone, progress }) {
  return (
    <article className={`metric-card metric-${tone}`}>
      <div className="metric-topline"><span className="metric-label">{label}</span><MetricIcon name={name} /></div>
      <div className="metric-value-row"><span className="metric-value">{value}</span>{unit && <span className="metric-unit">{unit}</span>}</div>
      <p className="metric-note">{note}</p>
      {typeof progress === "number" && <div className="occupancy-track" aria-label={`Occupancy ${progress}%`}><span style={{ width: `${progress}%` }} /></div>}
    </article>
  );
}

function DeviceCard({ device, isOn, setpoint, busy, onToggle, onSetpoint }) {
  const label = device === "ac" ? "Air conditioning" : device[0].toUpperCase() + device.slice(1);
  return (
    <article className={`device-card ${isOn ? "device-on" : "device-off"}`}>
      <div className="device-card-top">
        <span className={`device-symbol device-symbol-${device}`} aria-hidden="true">{device === "ac" ? "❄" : device === "fans" ? "◉" : "✦"}</span>
        <span className={`device-state ${isOn ? "is-on" : "is-off"}`}><i />{isOn ? "On" : "Off"}</span>
      </div>
      <div className="device-title">{label}</div>
      {device === "ac" && <label className="setpoint-control">Target temperature <select value={setpoint ?? 26} disabled={busy} onChange={(event) => onSetpoint(Number(event.target.value))}><option value="22">22°C</option><option value="24">24°C</option><option value="26">26°C</option><option value="28">28°C</option></select></label>}
      <button className="button button-subtle device-toggle" disabled={busy} onClick={() => onToggle(device, !isOn)}>{busy ? "Updating…" : `Manual override · turn ${isOn ? "off" : "on"}`}</button>
    </article>
  );
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return <div className="chart-tooltip"><span>{label}</span><strong>{Number(payload[0].value).toFixed(2)} kWh</strong></div>;
}

function App() {
  const [classrooms, setClassrooms] = useState([]);
  const [roomId, setRoomId] = useState("CLASSROOM_204");
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState("");
  const [busyDevice, setBusyDevice] = useState("");

  const loadDashboard = useCallback(async (selectedRoom = roomId, showLoading = false) => {
    if (showLoading) setLoading(true);
    try {
      const data = await apiRequest(`/api/dashboard?room_id=${encodeURIComponent(selectedRoom)}`);
      setDashboard(data);
      setError("");
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Unable to reach the backend.");
    } finally {
      setLoading(false);
    }
  }, [roomId]);

  useEffect(() => {
    let active = true;
    apiRequest("/api/classrooms")
      .then(({ classrooms: rooms }) => { if (active) setClassrooms(rooms || []); })
      .catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    const refresh = async () => {
      try {
        const data = await apiRequest(`/api/dashboard?room_id=${encodeURIComponent(roomId)}`);
        if (active) { setDashboard(data); setError(""); setLoading(false); }
      } catch (loadError) {
        if (active) { setError(loadError instanceof Error ? loadError.message : "Unable to reach the backend."); setLoading(false); }
      }
    };
    refresh();
    const timer = window.setInterval(refresh, POLL_INTERVAL_MS);
    return () => { active = false; window.clearInterval(timer); };
  }, [roomId]);

  const updateDashboard = useCallback((data) => {
    if (data?.dashboard) setDashboard(data.dashboard);
    else if (data?.readings) setDashboard(data);
    setError("");
  }, []);

  const changeScenario = async (scenario) => {
    setBusyAction("scenario"); setNotice("");
    try {
      const data = await apiRequest("/api/scenario", { method: "POST", body: JSON.stringify({ room_id: roomId, scenario }) });
      updateDashboard(data);
      setNotice("Simulation scenario updated. Pending plans from the previous scenario have expired.");
    } catch (requestError) { setError(requestError.message); }
    finally { setBusyAction(""); }
  };

  const decideAction = async (action, decision) => {
    setBusyAction(String(action.id)); setNotice("");
    try {
      const data = await apiRequest(`/api/actions/${action.id}/decision`, { method: "POST", body: JSON.stringify({ decision }) });
      updateDashboard(data);
      setNotice(decision === "approve" ? `${action.title} approved in the simulation.` : `${action.title} rejected. No simulated device command was applied.`);
    } catch (requestError) {
      setError(requestError.message);
      await loadDashboard(roomId);
    } finally { setBusyAction(""); }
  };

  const overrideDevice = async (device, isOn, setpoint) => {
    setBusyDevice(device); setNotice("");
    const body = { device };
    if (typeof isOn === "boolean") body.is_on = isOn;
    if (typeof setpoint === "number") body.setpoint_c = setpoint;
    try {
      const data = await apiRequest(`/api/rooms/${encodeURIComponent(roomId)}/devices`, { method: "PATCH", body: JSON.stringify(body) });
      updateDashboard(data);
      setNotice(`Manual override applied to the simulated ${device}.`);
    } catch (requestError) { setError(requestError.message); }
    finally { setBusyDevice(""); }
  };

  const downloadReport = () => {
    const rows = dashboard?.reports || [];
    if (!rows.length) return;
    const columns = ["time", "scenario", "occupancy", "temperature", "co2_ppm", "energy"];
    const csv = [columns.join(","), ...rows.map((row) => columns.map((key) => JSON.stringify(row[key] ?? "")).join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url; link.download = `${roomId.toLowerCase()}-energy-report.csv`; link.click();
    URL.revokeObjectURL(url);
  };

  const downloadOptimizationReport = () => {
    const rows = dashboard?.optimization_reports || [];
    if (!rows.length) return;
    const columns = ["time", "title", "device", "status", "before_kwh", "estimated_after_kwh", "estimated_saved_kwh", "result"];
    const csv = [columns.join(","), ...rows.map((row) => columns.map((key) => JSON.stringify(row[key] ?? "")).join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url; link.download = `${roomId.toLowerCase()}-optimization-report.csv`; link.click();
    URL.revokeObjectURL(url);
  };

  const readings = dashboard?.readings;
  const analysis = dashboard?.analysis;
  const analytics = dashboard?.analytics;
  const recommendations = dashboard?.recommendations || [];
  const activity = dashboard?.agent_activity || [];
  const history = dashboard?.history || [];
  const devices = readings?.devices || {};
  const severity = (analysis?.severity || "low").toLowerCase();
  const connectionState = error ? "offline" : dashboard ? "online" : "connecting";
  const averageLoad = useMemo(() => analytics?.average_energy?.toFixed(2) ?? "—", [analytics]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <a className="brand" href="#overview" aria-label="WATT AI home"><span className="brand-mark"><svg viewBox="0 0 28 28" fill="none" aria-hidden="true"><path d="M15.5 2.8 5.2 15.2h7.2l-.6 9.9 11-13.2h-7.4l.1-9.1Z" /></svg></span><span className="brand-name">WATT<span>AI</span></span></a>
          <nav className="main-nav" aria-label="Main navigation"><a className="nav-link nav-link-active" href="#overview">Overview</a><a className="nav-link" href="#agents">Agents</a><a className="nav-link" href="#reports">Reports</a></nav>
          <div className="topbar-status"><span className={`status-dot status-dot-${connectionState}`} /><span>{connectionState === "online" ? "Live simulation" : connectionState === "connecting" ? "Connecting" : "Backend offline"}</span></div>
        </div>
      </header>

      <main className="dashboard" id="overview">
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow">INNOVEX · AGENTIC AI · SMART ENERGY</p>
            <h1>WATT AI</h1>
            <p className="hero-tagline">Autonomous AI Agent for <span>Intelligent Energy Optimization</span></p>
            <p className="hero-description">Monitor classrooms, review explainable plans and measure simulated savings.</p>
            <div className="hero-meta">
              <label className="room-picker"><span>CLASSROOM</span><select aria-label="Select classroom" value={roomId} onChange={(event) => setRoomId(event.target.value)}>{classrooms.map((room) => <option value={room.room_id} key={room.room_id}>{room.name}</option>)}</select></label>
              <label className="room-picker scenario-picker"><span>DEMO SCENARIO</span><select aria-label="Select simulation scenario" disabled={busyAction === "scenario"} value={dashboard?.classroom?.scenario || "empty_waste"} onChange={(event) => changeScenario(event.target.value)}>{(dashboard?.scenario_options || []).map((scenario) => <option value={scenario.id} key={scenario.id}>{scenario.label}</option>)}</select></label>
            </div>
          </div>
          <div className="hero-graphic" aria-hidden="true"><div className="orbital orbital-one" /><div className="orbital orbital-two" /><div className="orbital orbital-three" /><div className="hero-bolt">W</div><span className="spark spark-one" /><span className="spark spark-two" /></div>
          <div className="hero-updated"><span className="updated-label">LATEST SAMPLE</span><strong>{readings ? timeLabel(readings.created_at) : loading ? "Loading…" : "Waiting"}</strong></div>
        </section>

        {error && <div className="connection-banner" role="status"><span className="banner-icon">!</span><div><strong>{error.includes("Failed to fetch") ? "Can’t reach the Flask backend" : "Dashboard update failed"}</strong><p>{error}. Start the backend at {API_BASE_URL} to resume live updates.</p></div></div>}
        {notice && <div className="notice-banner" role="status"><span>✓</span>{notice}<button aria-label="Dismiss message" onClick={() => setNotice("")}>×</button></div>}

        <div className="section-title-row"><div><p className="panel-kicker">ROOM SNAPSHOT</p><h2>{dashboard?.classroom?.name || "Classroom monitoring"}</h2></div><span className="simulation-pill"><i /> Simulated data</span></div>
        <section className="metric-grid" aria-label="Current classroom readings">
          <MetricCard name="occupancy" label="Occupancy" value={typeof readings?.occupancy === "number" ? readings.occupancy : "—"} unit={`/ ${readings?.capacity ?? "—"} people`} note={readings?.occupied ? "People detected in room" : "Room is currently empty"} tone="green" progress={readings?.utilization_percent} />
          <MetricCard name="temperature" label="Temperature" value={typeof readings?.temperature === "number" ? readings.temperature.toFixed(1) : "—"} unit="°C" note={readings?.temperature > 30 ? "Above 30°C comfort threshold" : "Within 30°C comfort threshold"} tone="amber" />
          <MetricCard name="co2" label="CO₂ level" value={readings?.co2_ppm ?? "—"} unit="ppm" note="Simulated indoor air reading" tone="violet" />
          <MetricCard name="energy" label="Energy per sample" value={typeof readings?.energy === "number" ? readings.energy.toFixed(2) : "—"} unit="kWh" note={`Average ${averageLoad} · total recorded ${analytics?.total_energy_kwh?.toFixed(2) ?? "0.00"} kWh`} tone="blue" />
        </section>

        <section className="device-section panel">
          <div className="panel-heading"><div><p className="panel-kicker">MEMBER 3 · SIMULATED DEVICES</p><h2>Classroom equipment</h2></div><span className="safe-note">Manual override is simulated</span></div>
          <div className="device-grid">
            {["lights", "fans", "ac"].map((device) => <DeviceCard key={device} device={device} isOn={Boolean(devices[device])} setpoint={devices.ac_setpoint_c} busy={busyDevice === device} onToggle={(name, isOn) => overrideDevice(name, isOn)} onSetpoint={(value) => overrideDevice("ac", undefined, value)} />)}
          </div>
          <p className="simulated-footnote">These controls update the software simulation only. No physical equipment is connected.</p>
        </section>

        <section className="content-grid">
          <article className="panel chart-panel">
            <div className="panel-heading"><div><p className="panel-kicker">MEMBER 1 · LIVE TREND</p><h2>Recent energy use</h2></div><span className="period-chip"><i /> Last {history.length} samples</span></div>
            <div className="chart-wrap">{history.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={history} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}><defs><linearGradient id="energyFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#2a8067" stopOpacity={0.22} /><stop offset="95%" stopColor="#2a8067" stopOpacity={0.01} /></linearGradient></defs><CartesianGrid vertical={false} stroke="#edf1ef" strokeDasharray="4 5" /><XAxis dataKey="time" tickFormatter={timeLabel} tickLine={false} axisLine={false} minTickGap={28} tick={{ fill: "#8a9691", fontSize: 11 }} /><YAxis tickLine={false} axisLine={false} width={44} tick={{ fill: "#8a9691", fontSize: 11 }} tickFormatter={(value) => Number(value).toFixed(1)} /><Tooltip content={<ChartTooltip />} /><Area type="monotone" dataKey="energy" name="Energy" stroke="#28765f" strokeWidth={2.5} fill="url(#energyFill)" activeDot={{ r: 5, fill: "#28765f", stroke: "#fff", strokeWidth: 3 }} isAnimationActive={false} /></AreaChart></ResponsiveContainer> : <div className="chart-empty"><span className="empty-pulse" /><strong>{loading ? "Waiting for sensor readings" : "No readings yet"}</strong><span>The trend builds as the simulation runs.</span></div>}</div>
            <div className="chart-footer"><span><i className="legend-swatch" /> Energy per sample</span><span>All values are simulated</span></div>
          </article>

          <aside className="panel insight-panel">
            <div className="panel-heading"><div><p className="panel-kicker">MEMBER 2 · DETECTION AGENT</p><h2>Energy insight</h2></div><span className={`severity-badge severity-${severity}`}>{analysis?.severity || "WAITING"}</span></div>
            <div className={`analysis-status analysis-${severity}`}><span className="analysis-status-icon">{severity === "high" ? "!" : severity === "medium" ? "↗" : "✓"}</span><div><strong>{analysis?.status || "Waiting for analysis"}</strong><p>{analysis?.message || "The agents are collecting the first reading."}</p></div></div>
            <div className="recommendations"><div className="recommendations-heading"><h3>Human approval queue</h3><span>{recommendations.length}</span></div>
              {recommendations.length ? <ul className="recommendation-list">{recommendations.map((action) => <li className="approval-item" key={action.id}><span className="action-check">{action.device === "ac" ? "AC" : action.device.slice(0, 1).toUpperCase()}</span><div className="approval-copy"><strong>{action.title}</strong><span>{action.description}</span></div><div className="approval-buttons"><button className="button button-approve" disabled={busyAction === String(action.id)} onClick={() => decideAction(action, "approve")}>{busyAction === String(action.id) ? "…" : "Approve"}</button><button className="button button-reject" disabled={busyAction === String(action.id)} onClick={() => decideAction(action, "reject")}>Reject</button></div></li>)}</ul> : <p className="recommendation-empty">No action is waiting for approval. The agents will add a plan when the current scenario needs one.</p>}
            </div>
            <div className="insight-footnote"><span className="footnote-icon">✦</span> Nothing runs automatically. A person must approve every agent plan.</div>
          </aside>
        </section>

        <section className="analytics-grid">
          <article className="panel savings-panel"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 4 · EVALUATION</p><h2>Estimated savings</h2></div><span className="simulation-pill compact-pill">Modelled</span></div><div className="savings-summary"><strong>{analytics?.estimated_savings_kwh?.toFixed(2) ?? "0.00"}</strong><span>kWh estimated</span><b>{analytics?.estimated_savings_percent ?? 0}%</b></div><p className="muted-copy">Savings are an estimate from approved simulated commands, not measured results.</p></article>
          <article className="panel before-after-panel"><div className="panel-heading"><div><p className="panel-kicker">BEFORE & AFTER</p><h2>Approved action estimates</h2></div><span className="period-chip">{analytics?.before_after?.length || 0} evaluated</span></div><div className="comparison-chart">{analytics?.before_after?.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={analytics.before_after.slice(0, 6)} margin={{ top: 10, right: 8, left: -18, bottom: 2 }}><CartesianGrid vertical={false} stroke="#edf1ef" strokeDasharray="4 5" /><XAxis dataKey="action" tickLine={false} axisLine={false} interval={0} tick={{ fill: "#87948e", fontSize: 9 }} /><YAxis tickLine={false} axisLine={false} width={42} tick={{ fill: "#87948e", fontSize: 10 }} /><Tooltip /><Legend wrapperStyle={{ fontSize: 10 }} /><Bar dataKey="before" name="Before · estimated kWh" fill="#9db7aa" radius={[5, 5, 0, 0]} /><Bar dataKey="estimated_after" name="After · estimated kWh" fill="#39866b" radius={[5, 5, 0, 0]} /></BarChart></ResponsiveContainer> : <div className="chart-empty"><strong>Approve a recommendation to compare</strong><span>Estimated before and after values will be recorded here.</span></div>}</div></article>
          <article className="panel device-chart-panel"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 4 · DEVICE ANALYSIS</p><h2>Use by device</h2></div><span className="period-chip">Current sample</span></div><div className="comparison-chart">{analytics?.device_breakdown?.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={analytics.device_breakdown} margin={{ top: 10, right: 8, left: -18, bottom: 2 }}><CartesianGrid vertical={false} stroke="#edf1ef" strokeDasharray="4 5" /><XAxis dataKey="device" tickLine={false} axisLine={false} tick={{ fill: "#87948e", fontSize: 9 }} /><YAxis tickLine={false} axisLine={false} width={42} tick={{ fill: "#87948e", fontSize: 10 }} /><Tooltip formatter={(value) => [`${Number(value).toFixed(2)} kWh`, "Estimated use"]} /><Bar dataKey="energy" name="Estimated kWh" fill="#679d80" radius={[5, 5, 0, 0]} /></BarChart></ResponsiveContainer> : <div className="chart-empty"><strong>Waiting for a device sample</strong></div>}</div><p className="chart-note">Component estimates use simulated device load values.</p></article>
          <article className="panel occupancy-chart-panel"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 4 · OCCUPANCY HISTORY</p><h2>Room use over time</h2></div><span className="period-chip">Last {history.length} samples</span></div><div className="comparison-chart">{history.length ? <ResponsiveContainer width="100%" height="100%"><LineChart data={history} margin={{ top: 10, right: 8, left: -18, bottom: 2 }}><CartesianGrid vertical={false} stroke="#edf1ef" strokeDasharray="4 5" /><XAxis dataKey="time" tickFormatter={timeLabel} tickLine={false} axisLine={false} minTickGap={28} tick={{ fill: "#87948e", fontSize: 9 }} /><YAxis tickLine={false} axisLine={false} width={42} tick={{ fill: "#87948e", fontSize: 10 }} /><Tooltip labelFormatter={timeLabel} /><Line type="monotone" dataKey="occupancy" name="People" stroke="#558c70" strokeWidth={2.5} dot={false} isAnimationActive={false} /></LineChart></ResponsiveContainer> : <div className="chart-empty"><strong>Waiting for occupancy readings</strong></div>}</div></article>
        </section>

        <section className="bottom-grid">
          <article className="panel agent-panel" id="agents"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 2 · CENTRAL ORCHESTRATOR</p><h2>Agent activity</h2></div><span className="period-chip">7 agents</span></div><p className="learning-note">{dashboard?.learning?.note || "The learning agent will summarize past decisions."}</p><ol className="agent-timeline">{activity.slice(0, 12).map((event) => <li key={event.id}><span className={`agent-node node-${event.status}`} /><div><div className="agent-event-top"><strong>{event.agent}</strong><time>{timeLabel(event.created_at)}</time></div><p>{event.summary}</p></div></li>)}{!activity.length && <li className="empty-agent">Activity appears after the first monitoring cycle.</li>}</ol></article>
          <article className="panel system-panel"><div className="system-copy"><p className="panel-kicker">MEMBER 3 · DATA STORE</p><h2>Sensor and database status</h2><p>{connectionState === "online" ? `${analytics?.total_readings ?? 0} simulated samples saved for this classroom.` : connectionState === "connecting" ? "Connecting to the local Flask API." : "Start the Flask app to reconnect the dashboard."}</p><p className="simulation-disclaimer">{dashboard?.simulation_notice || "This prototype simulates readings and never controls real equipment."}</p></div><div className={`system-visual system-${connectionState}`}><span className="system-ring system-ring-one" /><span className="system-ring system-ring-two" /><span className="system-core" /><span className="system-signal" /></div></article>
        </section>

        <section className="panel reports-panel" id="reports"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 4 · HISTORICAL REPORT</p><h2>Recent sensor readings</h2></div><button className="button button-subtle" onClick={downloadReport} disabled={!dashboard?.reports?.length}>Download CSV</button></div><div className="table-scroll"><table><thead><tr><th>Time</th><th>Scenario</th><th>Occupancy</th><th>Temperature</th><th>CO₂</th><th>Energy</th></tr></thead><tbody>{(dashboard?.reports || []).map((row, index) => <tr key={`${row.time}-${index}`}><td>{new Date(row.time).toLocaleString()}</td><td>{row.scenario.replaceAll("_", " ")}</td><td>{row.occupancy}</td><td>{Number(row.temperature).toFixed(1)}°C</td><td>{row.co2_ppm} ppm</td><td>{Number(row.energy).toFixed(2)} kWh</td></tr>)}{!dashboard?.reports?.length && <tr><td colSpan="6" className="empty-table">Reports will fill as readings are collected.</td></tr>}</tbody></table></div></section>

        <section className="panel reports-panel optimization-reports"><div className="panel-heading"><div><p className="panel-kicker">MEMBER 4 · HISTORICAL OPTIMIZATION REPORT</p><h2>Human decisions and estimated results</h2></div><button className="button button-subtle" onClick={downloadOptimizationReport} disabled={!dashboard?.optimization_reports?.length}>Download decisions CSV</button></div><div className="table-scroll"><table><thead><tr><th>Time</th><th>Recommendation</th><th>Device</th><th>Decision</th><th>Before</th><th>After estimate</th><th>Saved estimate</th></tr></thead><tbody>{(dashboard?.optimization_reports || []).map((row) => <tr key={row.id}><td>{new Date(row.time).toLocaleString()}</td><td>{row.title}</td><td>{row.device}</td><td><span className={`report-status status-${row.status}`}>{row.status}</span></td><td>{row.before_kwh == null ? "—" : `${Number(row.before_kwh).toFixed(2)} kWh`}</td><td>{row.estimated_after_kwh == null ? "—" : `${Number(row.estimated_after_kwh).toFixed(2)} kWh`}</td><td>{row.estimated_saved_kwh == null ? "—" : `${Number(row.estimated_saved_kwh).toFixed(2)} kWh`}</td></tr>)}{!dashboard?.optimization_reports?.length && <tr><td colSpan="7" className="empty-table">Recommendations and human decisions will appear here.</td></tr>}</tbody></table></div></section>

        <footer className="page-footer"><span>INNOVEX · WOXSEN UNIVERSITY AGENTIC AI HACKATHON</span><span>Simulated prototype · Human approval required</span></footer>
      </main>
    </div>
  );
}

export default App;

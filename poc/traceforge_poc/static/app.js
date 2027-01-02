const $ = (id) => document.getElementById(id);
const chart = $("metricsChart");
const ctx = chart.getContext("2d");
let latestState = null;
let toastTimer = null;

function showToast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function renderAgents(agents) {
  $("agentCount").textContent = agents.length;
  const container = $("agentsList");
  if (!agents.length) {
    container.innerHTML = '<div class="empty-state">No agents connected.<br>Start the local agent to begin.</div>';
    return;
  }
  container.replaceChildren();
  for (const agent of agents) {
    const row = document.createElement("div");
    row.className = "agent-row";
    const avatar = document.createElement("div");
    avatar.className = "agent-avatar";
    avatar.textContent = (agent.hostname || "AG").slice(0, 2).toUpperCase();
    const info = document.createElement("div");
    info.className = "agent-info";
    const name = document.createElement("strong");
    name.textContent = agent.hostname;
    const detail = document.createElement("small");
    const latest = agent.latest || {};
    detail.textContent = `CPU ${Number(latest.cpu_percent || 0).toFixed(1)}% · RAM ${Number(latest.memory_percent || 0).toFixed(1)}% · ${latest.process_count || 0} processes`;
    info.append(name, detail);
    const status = document.createElement("span");
    status.className = `status ${agent.connected ? "" : "offline"}`;
    const dot = document.createElement("i");
    status.append(dot, document.createTextNode(agent.connected ? "ONLINE" : "STALE"));
    row.append(avatar, info, status);
    container.append(row);
  }
}

function drawChart(samples) {
  const width = chart.clientWidth || 600;
  const height = 190;
  const scale = window.devicePixelRatio || 1;
  chart.width = Math.floor(width * scale);
  chart.height = Math.floor(height * scale);
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const left = 32, right = 10, top = 12, bottom = 25;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  ctx.font = "10px Inter, sans-serif";
  ctx.fillStyle = "#71819a";
  ctx.strokeStyle = "#233149";
  ctx.lineWidth = 1;
  for (let v = 0; v <= 100; v += 25) {
    const y = top + plotH - (v / 100) * plotH;
    ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width - right, y); ctx.stroke();
    ctx.fillText(String(v), 5, y + 3);
  }
  const rows = samples.slice(-60);
  if (!rows.length) {
    $("chartEmpty").style.display = "block";
    return;
  }
  $("chartEmpty").style.display = "none";
  const series = [
    {key: "cpu_percent", color: "#53d8d0"},
    {key: "memory_percent", color: "#6e9dff"},
  ];
  for (const line of series) {
    ctx.strokeStyle = line.color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    rows.forEach((sample, index) => {
      const x = left + (rows.length === 1 ? plotW : (index / (rows.length - 1)) * plotW);
      const value = Math.max(0, Math.min(100, Number(sample[line.key] || 0)));
      const y = top + plotH - (value / 100) * plotH;
      if (index === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
}

function renderTraces(traces) {
  const container = $("tracesList");
  if (!traces.length) {
    container.innerHTML = '<div class="empty-state">No traces yet. Run the RAG simulation to create your first request timeline.</div>';
    return;
  }
  container.replaceChildren();
  for (const trace of traces) {
    const row = document.createElement("article");
    row.className = "trace-row";
    const summary = document.createElement("div");
    summary.className = "trace-summary";
    const titleWrap = document.createElement("div");
    const name = document.createElement("div");
    name.className = "trace-name";
    name.textContent = trace.name;
    const meta = document.createElement("div");
    meta.className = "trace-meta";
    meta.textContent = `${trace.trace_id.slice(0, 8)}… · ${new Date(trace.started_at).toLocaleTimeString()} · ${trace.status.toUpperCase()}`;
    titleWrap.append(name, meta);
    const duration = document.createElement("div");
    duration.className = "trace-duration";
    duration.textContent = `${Number(trace.duration_ms).toFixed(0)} ms`;
    summary.append(titleWrap, duration);
    const bars = document.createElement("div");
    bars.className = "trace-bars";
    for (const span of trace.spans) {
      const segment = document.createElement("i");
      segment.title = `${span.label}: ${Number(span.duration_ms).toFixed(1)} ms`;
      segment.style.width = `${Math.max(2, Number(span.duration_ms) / Math.max(1, trace.duration_ms) * 100)}%`;
      bars.append(segment);
    }
    const chips = document.createElement("div");
    chips.className = "trace-spans";
    for (const span of trace.spans) {
      const chip = document.createElement("span");
      chip.className = "span-chip";
      chip.textContent = `${span.label}: ${Number(span.duration_ms).toFixed(0)} ms`;
      chips.append(chip);
    }
    const disclaimer = document.createElement("div");
    disclaimer.className = "trace-disclaimer";
    disclaimer.textContent = "Synthetic local trace. Generation is simulated; no external model is called.";
    row.append(summary, bars, chips, disclaimer);
    container.append(row);
  }
}

function render(state) {
  latestState = state;
  const agents = state.agents || [];
  const latest = agents.map(a => a.latest).filter(Boolean).sort((a, b) => b.timestamp.localeCompare(a.timestamp))[0];
  if (latest) {
    $("cpuValue").innerHTML = `${Number(latest.cpu_percent).toFixed(1)}<small>%</small>`;
    $("memoryValue").innerHTML = `${Number(latest.memory_percent).toFixed(1)}<small>%</small>`;
    $("cpuNote").textContent = `${latest.hostname} · live sample`;
    $("memoryNote").textContent = `${Number(latest.memory_used_mb).toFixed(0)} MB of ${Number(latest.memory_total_mb).toFixed(0)} MB`;
    $("cpuBar").style.width = `${latest.cpu_percent}%`;
    $("memoryBar").style.width = `${latest.memory_percent}%`;
  }
  $("connectionsValue").textContent = state.stats.active_tcp_connections;
  $("eventsValue").textContent = state.stats.accepted_events;
  $("ingestAddress").textContent = `${state.ingest.host}:${state.ingest.port}`;
  renderAgents(agents);
  drawChart(state.samples || []);
  renderTraces(state.traces || []);
}

async function refresh() {
  try {
    const response = await fetch("/api/state", {cache: "no-store"});
    if (!response.ok) throw new Error(`Dashboard API returned ${response.status}`);
    render(await response.json());
  } catch (error) {
    showToast(`Dashboard update failed: ${error.message}`);
  }
}

$("runTrace").addEventListener("click", async () => {
  const button = $("runTrace");
  button.disabled = true;
  button.textContent = "Running simulation…";
  try {
    const response = await fetch("/api/demo/rag", {method: "POST"});
    if (!response.ok) throw new Error(`Simulation returned ${response.status}`);
    const trace = await response.json();
    showToast(`RAG trace recorded · ${trace.duration_ms.toFixed(0)} ms`);
    await refresh();
  } catch (error) {
    showToast(`Could not run simulation: ${error.message}`);
  } finally {
    button.disabled = false;
    button.innerHTML = "<span>▶</span> Run RAG simulation";
  }
});

window.addEventListener("resize", () => { if (latestState) drawChart(latestState.samples || []); });
refresh();
setInterval(refresh, 1500);

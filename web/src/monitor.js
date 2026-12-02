// Live monitoring dashboard: polls GET /api/monitor (src/serving/server.py), which runs the same
// report as `make monitor` (src/monitoring/report.py) over the collected telemetry, and draws one
// chart per signal with its limit and the alerts that fired.
//
// A monitor token (PII_MONITOR_TOKEN on the server) can be given as /monitor#token=... (the
// fragment never reaches the server or its logs) or typed in when the API asks for it.

const $ = (id) => document.getElementById(id);
const el = {
  status: $("status"), window: $("window"), minEvents: $("min-events"), auto: $("auto"),
  updated: $("updated"), tokenForm: $("token-form"), token: $("token"), model: $("t-model"),
  events: $("t-events"), lookback: $("t-lookback"), last: $("t-last"), backends: $("t-backends"),
  banner: $("banner"), charts: $("charts"), alerts: $("alerts"), alertCount: $("alert-count"),
};

const PANELS = [
  // key, title, alert signals, limit keys, number format
  ["unk_rate", "Unknown-character rate", ["unk_rate"], ["unk_rate"], (v) => v.toFixed(4)],
  ["label_js_distance", "Label mix vs reference (JS distance)", ["label_drift"], ["label_js_distance"], (v) => v.toFixed(3)],
  ["spans_per_1k_chars", "Spans per 1,000 characters", ["under_redaction", "over_redaction"], ["spans_per_1k_low", "spans_per_1k_high"], (v) => v.toFixed(2)],
  ["low_conf_share", "Low-confidence span share", ["low_confidence"], ["low_conf_share"], (v) => v.toFixed(3)],
  ["latency_p95_ms", "Latency p95 (ms)", ["latency"], ["latency_p95_ms"], (v) => Math.round(v).toString()],
  ["error_rate", "Error rate", ["errors"], ["error_rate"], (v) => v.toFixed(3)],
];
const SUBTITLES = {
  unk_rate: "Input: characters the model never saw (new script, encoding bug)",
  label_js_distance: "Prediction: which kinds of PII are being found",
  spans_per_1k_chars: "Prediction: below the band = possible under-redaction, above = over-redaction",
  low_conf_share: "Prediction: the model is unsure about current inputs",
  latency_p95_ms: "Service: redaction must not delay sending (target 500 ms)",
  error_rate: "Service: invalid inputs and model failures",
};

const hashToken = new URLSearchParams(location.hash.slice(1)).get("token");
if (hashToken) {
  sessionStorage.setItem("monitorToken", hashToken);
  history.replaceState(null, "", location.pathname);
}
const token = () => sessionStorage.getItem("monitorToken") || "";

function svg(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}

function windowLabel(label, minutes) {
  if (minutes >= 1440) return label.slice(5); // MM-DD
  const t = new Date(`${label}:00Z`); // window start, UTC -> local time
  return t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function chart(panel, data) {
  const [key, title, signals, limitKeys, fmt] = panel;
  const W = 420, H = 190, L = 46, R = 10, T = 10, B = 26;
  const box = document.createElement("div");
  box.className = "panel chart";
  const h3 = document.createElement("h3");
  h3.textContent = title;
  const sub = document.createElement("p");
  sub.className = "sub";
  sub.textContent = SUBTITLES[key];
  box.append(h3, sub);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": title });
  box.append(root);

  const wins = data.windows;
  const pts = wins.map((w, i) => ({ i, w, v: w.signals[key] })).filter((p) => p.v !== null && p.v !== undefined);
  const lims = limitKeys.map((lk) => wins.map((w, i) => ({ i, v: w.limits ? w.limits[lk] : null })).filter((p) => p.v !== null));
  if (!pts.length) {
    root.append(svg("text", { x: W / 2, y: H / 2, "text-anchor": "middle", class: "empty" }, "No data in this period yet"));
    return box;
  }
  // Scale from evaluated windows and limits: a window with a handful of events can be extreme
  // (it is drawn grey, pinned to the edge) and must not flatten the rest of the chart.
  const scaled = pts.some((p) => p.w.evaluated) ? pts.filter((p) => p.w.evaluated) : pts;
  const values = [...scaled.map((p) => p.v), ...lims.flat().map((p) => p.v)];
  const lo = Math.min(0, ...values);
  const hi = Math.max(...values) * 1.12 || 1;
  const x = (i) => (wins.length === 1 ? L + (W - L - R) / 2 : L + (i * (W - L - R)) / (wins.length - 1));
  const y = (v) => Math.min(H - B, Math.max(T, T + (H - T - B) * (1 - (v - lo) / (hi - lo))));

  root.append(svg("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, class: "axis" }));
  for (const v of [lo, (lo + hi) / 2, hi]) {
    root.append(svg("text", { x: L - 6, y: y(v) + 3, "text-anchor": "end", class: "tick" }, fmt(v)));
  }
  const first = wins[0].window, last = wins[wins.length - 1].window;
  root.append(svg("text", { x: L, y: H - 8, class: "tick" }, windowLabel(first, data.window_minutes)));
  if (wins.length > 1) {
    root.append(svg("text", { x: W - R, y: H - 8, "text-anchor": "end", class: "tick" }, windowLabel(last, data.window_minutes)));
  }
  for (const line of lims) {
    if (!line.length) continue;
    const d = line.map((p, j) => `${j ? "L" : "M"}${x(p.i) - (line.length > 1 ? 0 : 8)},${y(p.v)}`).join(" ");
    root.append(svg("path", { d: line.length > 1 ? d : `${d} L${x(line[0].i) + 8},${y(line[0].v)}`, class: "limit" }));
  }
  if (pts.length > 1) {
    root.append(svg("path", { d: pts.map((p, j) => `${j ? "L" : "M"}${x(p.i)},${y(p.v)}`).join(" "), class: "series" }));
  }
  for (const p of pts) {
    const fired = p.w.alerts.some((a) => signals.includes(a.signal));
    const cls = fired ? "pt fired" : p.w.evaluated ? "pt" : "pt idle";
    const c = svg("circle", { cx: x(p.i), cy: y(p.v), r: fired ? 5.5 : 4, class: cls });
    const limitText = limitKeys.map((lk) => (p.w.limits ? fmt(p.w.limits[lk]) : "–")).join(" / ");
    const state = fired ? "ALERT" : p.w.evaluated ? "ok" : `not evaluated (${p.w.n_redactions} redactions)`;
    c.append(svg("title", {}, `${windowLabel(p.w.window, data.window_minutes)}: ${fmt(p.v)} (limit ${limitText}), ${state}`));
    root.append(c);
  }
  return box;
}

function render(data) {
  el.model.textContent = data.model_version;
  el.events.textContent = data.totals.events.toLocaleString();
  const hours = data.lookback_minutes / 60;
  el.lookback.textContent = hours >= 48 ? `last ${hours / 24} days` : `last ${hours} hours`;
  el.last.textContent = data.totals.last_event_at ? new Date(data.totals.last_event_at).toLocaleTimeString() : "none yet";
  const b = Object.entries(data.totals.backends).map(([k, v]) => `${k} ${v}`).join(", ");
  el.backends.textContent = b || "–";

  // Banner: the latest evaluated window's alerts (with actions); a note when the current window
  // does not have enough redactions yet.
  el.banner.replaceChildren();
  el.banner.className = "panel banner";
  const latest = data.windows[data.windows.length - 1];
  const evaluated = data.windows.filter((w) => w.evaluated);
  const shown = evaluated[evaluated.length - 1];
  if (!data.has_reference) {
    el.banner.textContent = "No reference profile for this model: re-export it with make export-web to enable alerts.";
  } else if (!latest) {
    el.banner.textContent = "No telemetry in this period yet. Redact a prompt on the demo or chat page.";
  } else {
    if (!latest.evaluated) {
      const note = document.createElement("span");
      note.className = "note";
      note.textContent = `Current window (${windowLabel(latest.window, data.window_minutes)}): ${latest.n_redactions} of ${data.min_events} redactions needed before it is evaluated.`;
      el.banner.append(note);
    }
    if (!shown) {
      el.banner.append("No window has enough redactions to evaluate yet.");
    } else if (shown.alerts.length) {
      el.banner.classList.add("alert");
      const strong = document.createElement("strong");
      strong.textContent = `${shown.alerts.length} alert(s) in the window starting ${windowLabel(shown.window, data.window_minutes)} (${shown.n_redactions} redactions):`;
      const ul = document.createElement("ul");
      for (const a of shown.alerts) {
        const li = document.createElement("li");
        li.textContent = `${a.signal}: ${a.detail} = ${a.value} (limit ${a.threshold}). ${a.action}`;
        ul.append(li);
      }
      el.banner.append(strong, ul);
    } else {
      el.banner.classList.add("ok");
      el.banner.append(`No alerts in the window starting ${windowLabel(shown.window, data.window_minutes)} (${shown.n_redactions} redactions).`);
    }
  }

  el.charts.replaceChildren(...PANELS.map((p) => chart(p, data)));

  const rows = data.windows.flatMap((w) => w.alerts.map((a) => ({ w, a }))).reverse();
  el.alertCount.textContent = rows.length ? `${rows.length} in this period` : "none in this period";
  el.alerts.replaceChildren(
    ...rows.map(({ w, a }) => {
      const tr = document.createElement("tr");
      const cells = [windowLabel(w.window, data.window_minutes), a.signal, a.value, a.threshold, a.action];
      cells.forEach((v, i) => {
        const td = document.createElement("td");
        td.textContent = String(v);
        if (i === 1) td.className = "sig";
        if (i === 2 || i === 3) td.className = "num";
        tr.append(td);
      });
      return tr;
    }),
  );
}

async function refresh() {
  const url = `/api/monitor?window=${el.window.value}&min_events=${el.minEvents.value}`;
  try {
    const res = await fetch(url, { headers: token() ? { Authorization: `Bearer ${token()}` } : {} });
    if (res.status === 401) {
      el.tokenForm.hidden = false;
      el.status.textContent = token() ? "Wrong token" : "Token required";
      el.status.className = "status failed";
      return;
    }
    if (!res.ok) throw new Error((await res.json()).error || res.statusText);
    el.tokenForm.hidden = true;
    render(await res.json());
    el.status.textContent = "Live";
    el.status.className = "status ready";
    el.updated.textContent = `Updated ${new Date().toLocaleTimeString()}`;
  } catch (err) {
    el.status.textContent = "Disconnected";
    el.status.className = "status failed";
    el.updated.textContent = String(err.message || err);
  }
}

el.tokenForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sessionStorage.setItem("monitorToken", el.token.value.trim());
  el.token.value = "";
  refresh();
});
el.window.addEventListener("change", refresh);
el.minEvents.addEventListener("change", refresh);
setInterval(() => { if (el.auto.checked && !document.hidden) refresh(); }, 5000);
refresh();

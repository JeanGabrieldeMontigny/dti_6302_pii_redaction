// Chat demo: a real LLM conversation where the provider only sees placeholders.
//
// Per message: redact in the browser (redactor.js) -> numbered placeholders (vault.js) -> POST the
// redacted conversation to /api/chat (the server adds the API key and forwards to OpenRouter)
// -> stream the reply -> swap placeholders back to real values for display. The vault and the
// original text live only in this page's memory: "New chat" or a reload forgets them.
//
// ?backend=cpu|webgl forces a TF.js backend (to compare latency on a phone).
//
// TF.js is imported by path, not through an import map: Safari supports import maps only from
// iOS 16.4, and this page must run on old phones.
import * as tf from "/vendor/tfjs/tf.fesm.min.js";
import { errorEvent, loadBundle, RedactionError, telemetryEvent } from "./redactor.js";
import { TOKEN_RE, Vault } from "./vault.js";

const SAMPLES = {
  email:
    "Write a short, friendly email to my landlord Daniel Okafor (daniel.okafor@gmail.com) saying " +
    "I'll be late with rent this month. I'm Priya Raman, apartment 4B at 2210 Maple Avenue, " +
    "Springfield. Sign it with my name and phone number 217-555-0148.",
  support:
    "I purchased a new television from your store on 2023-09-15. My name is Joseph Zarecki. " +
    "I can be reached at 727-360-0442 or via email at josephzarecki55@yahoo.com. Reply to me " +
    "by name and confirm how you'll contact me.",
  medical:
    "Summarize this note for the patient in plain language, addressed to them by name: patient " +
    "Maria Gonzalez, born 1984-07-02, MRN 4471-882-19, blood type B+, works as a pharmacist in " +
    "Tucson, Arizona. Insurance member ID HPB-55102938.",
  french:
    "Bonjour, je m'appelle Marie Tremblay. Mon NAS est 046 454 286 et j'habite au 1234 rue " +
    "Saint-Denis, Montréal (Québec) H2X 1Y4. Écris une lettre à mon propriétaire avec mon adresse.",
};

const $ = (id) => document.getElementById(id);
const el = {
  status: $("model-status"),
  banner: $("banner"),
  transcript: $("transcript"),
  empty: $("empty"),
  composer: $("composer"),
  prompt: $("prompt"),
  send: $("send"),
  preview: $("preview"),
  previewText: $("preview-text"),
  composerMeta: $("composer-meta"),
  vaultCount: $("vault-count"),
  vaultRows: $("vault-rows"),
  perf: $("perf"),
  perfSummary: $("perf-summary"),
  telemetry: $("telemetry-json"),
  footer: $("footer-model"),
  picker: $("llm-picker"),
  newChat: $("new-chat"),
};

let vault = new Vault();
const MAX_HISTORY_MESSAGES = 60; // the server's limits (src/serving/llm.py)
const MAX_HISTORY_BYTES = 180_000;
const state = {
  view: "user", // "user" | "provider"
  messages: [], // { role, provider, parts?, meta, pending?, node }
  busy: false,
  abort: null, // AbortController of the turn in progress (Stop)
  chatId: 0, // bumped by "New chat", so a turn that finishes afterwards changes nothing
  llmModel: null,
};
const perf = { loadS: null, backend: "unknown", redactMs: [], firstTokenMs: [], replyMs: [] };
let redactor = null;
let previewTimer = null;

// --- Rendering ------------------------------------------------------------------------------

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

const tagHtml = (token) => `<span class="tag">${escapeHtml(token)}</span>`;

// Provider view of any text: placeholders styled as tags, everything else verbatim.
function providerHtml(text) {
  let html = "";
  let cursor = 0;
  for (const m of text.matchAll(TOKEN_RE)) {
    html += escapeHtml(text.slice(cursor, m.index)) + tagHtml(m[0]);
    cursor = m.index + m[0].length;
  }
  return html + escapeHtml(text.slice(cursor));
}

// User view of the user's own message: the original text, detected PII highlighted.
function userPartsHtml(parts) {
  return parts
    .map((p) => {
      if (!p.entry) return escapeHtml(p.text);
      const how = p.recalled ? "already in the vault" : `score ${p.score.toFixed(2)}`;
      const title = `${p.entry.token} · ${p.entry.label} · ${how}`;
      return `<mark class="pii${p.recalled ? " recalled" : ""}" title="${escapeHtml(title)}">${escapeHtml(p.text)}</mark>`;
    })
    .join("");
}

// User view of the LLM's reply: placeholders swapped back to the real values, highlighted.
function restoredHtml(text) {
  return vault
    .restore(text)
    .map((p) =>
      p.entry
        ? `<mark class="restored" title="${escapeHtml(`restored from ${p.entry.token}`)}">${escapeHtml(p.entry.value)}</mark>`
        : escapeHtml(p.text),
    )
    .join("");
}

function messageHtml(m) {
  if (state.view === "provider") return providerHtml(m.provider);
  return m.role === "user" ? userPartsHtml(m.parts) : restoredHtml(m.provider);
}

function renderMessage(m) {
  if (!m.node) {
    m.node = document.createElement("li");
    m.node.innerHTML = '<div class="bubble"></div><div class="meta"></div>';
    el.transcript.append(m.node);
  }
  m.node.className = `msg ${m.role}${m.pending ? " pending" : ""}`;
  m.node.querySelector(".bubble").innerHTML = messageHtml(m);
  m.node.querySelector(".meta").textContent = m.meta ?? "";
}

function renderAll() {
  document.body.classList.toggle("view-provider", state.view === "provider");
  el.empty.hidden = state.messages.length > 0;
  for (const m of state.messages) renderMessage(m);
  renderVault();
}

// Follow the conversation only if the reader is already at its end (or `force`), so a streaming
// reply does not drag someone who scrolled up. Desktop: the transcript scrolls; phone: the
// page scrolls, and the transcript's end is the composer's top.
function nearEnd() {
  const t = el.transcript;
  if (t.scrollHeight > t.clientHeight + 1) return t.scrollHeight - t.scrollTop - t.clientHeight < 120;
  return el.composer.getBoundingClientRect().top - window.innerHeight < 160;
}

function scrollToEnd(force = false) {
  if (!force && !nearEnd()) return;
  el.transcript.scrollTop = el.transcript.scrollHeight;
  const last = el.transcript.lastElementChild;
  if (last && el.transcript.scrollHeight <= el.transcript.clientHeight + 1) {
    const overlap = last.getBoundingClientRect().bottom - el.composer.getBoundingClientRect().top;
    if (overlap > -8) window.scrollBy({ top: overlap + 8 });
  }
}

// In "Provider sees", real values are masked here too (safe to screen-share that view).
function renderVault() {
  el.vaultCount.textContent = String(vault.size);
  const masked = state.view === "provider";
  el.vaultRows.innerHTML = vault
    .entries()
    .map((e) => {
      const value = masked ? "•••" : escapeHtml(e.value);
      const action = e.forgotten
        ? `<button type="button" class="icon undo" data-forget="${e.id}" data-undo title="Hide this value again" aria-label="Hide ${e.id} again">↺</button>`
        : `<button type="button" class="icon forget" data-forget="${e.id}" title="Not personal: send it as typed from now on" aria-label="Forget ${e.id}">×</button>`;
      return `<tr class="${e.forgotten ? "forgotten" : ""}"><td>${tagHtml(e.token)}</td><td>${value}</td><td>${action}</td></tr>`;
    })
    .join("");
}

function renderSendButton() {
  if (state.busy) {
    el.send.textContent = "Stop";
    el.send.setAttribute("aria-label", "Stop the reply");
    el.send.classList.add("stop");
    el.send.disabled = false;
    return;
  }
  el.send.textContent = "Send";
  el.send.setAttribute("aria-label", "Send");
  el.send.classList.remove("stop");
  el.send.disabled = !redactor || !el.prompt.value.trim();
}

function stop() {
  state.abort?.abort();
}

// Coalesce streaming renders to one per frame (old phones).
let frameRequested = false;
function renderSoon(m) {
  if (frameRequested) return;
  frameRequested = true;
  requestAnimationFrame(() => {
    frameRequested = false;
    renderMessage(m);
    scrollToEnd();
  });
}

const median = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.floor((s.length - 1) / 2)];
};
const p95 = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.ceil(0.95 * s.length) - 1)];
};
const ms = (x) => (x == null ? "–" : `${Math.round(x).toLocaleString()} ms`);

function renderPerf() {
  const r = perf.redactMs;
  const rows = [
    ["Backend", perf.backend],
    ["Model load", perf.loadS == null ? "–" : `${perf.loadS.toFixed(1)} s`],
    ["Redactions", String(r.length)],
    ["Redaction last", ms(r[r.length - 1])],
    ["Redaction median", ms(median(r))],
    ["Redaction p95", ms(p95(r))],
    ["LLM first token (median)", ms(median(perf.firstTokenMs))],
    ["LLM full reply (median)", ms(median(perf.replyMs))],
    ["Device", `${navigator.hardwareConcurrency ?? "?"} cores · ${navigator.deviceMemory ? `${navigator.deviceMemory} GB` : "? GB"}`],
  ];
  el.perf.innerHTML = rows.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("");
  el.perfSummary.textContent = r.length ? `median ${ms(median(r))}` : perf.backend;
}

function showBanner(message) {
  el.banner.textContent = message;
  el.banner.hidden = !message;
}

// --- Redaction ------------------------------------------------------------------------------

async function redact(text) {
  const out = await redactor.redact(text);
  perf.redactMs.push(out.latency_ms);
  renderPerf();
  return out;
}

// Live "Sent as" preview while typing. Uses a scratch vault so typing does not consume numbers.
async function updatePreview() {
  const text = el.prompt.value;
  renderSendButton();
  if (!redactor || !text.trim()) {
    el.preview.hidden = true;
    el.composerMeta.textContent = "";
    return;
  }
  try {
    const out = await redactor.redact(text);
    if (el.prompt.value !== text) return;
    const { text: provider, parts } = vault.clone().pseudonymize(text, out.spans);
    el.previewText.innerHTML = providerHtml(provider);
    el.preview.hidden = false;
    const n = parts.filter((p) => p.entry).length;
    el.composerMeta.textContent = `${n} value${n === 1 ? "" : "s"} hidden · ${Math.round(out.latency_ms)} ms on ${perf.backend}`;
  } catch (err) {
    el.preview.hidden = true;
    el.composerMeta.textContent = err instanceof RedactionError ? err.message : `Model error: ${err.message}`;
  }
}

function schedulePreview() {
  autoGrow();
  clearTimeout(previewTimer);
  previewTimer = setTimeout(updatePreview, 250);
}

function autoGrow() {
  el.prompt.style.height = "auto";
  el.prompt.style.height = `${el.prompt.scrollHeight + 2}px`;
}

// --- Telemetry (statistics only, as in the redaction demo) ----------------------------------

async function postTelemetry(event) {
  el.telemetry.textContent = JSON.stringify(event, null, 2);
  try {
    await fetch("/api/telemetry", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    });
  } catch {
    // monitoring must never block the user
  }
}

// --- Sending --------------------------------------------------------------------------------

// Server-Sent Events from /api/chat: yields each event's JSON. Handles CRLF and multi-line
// data fields; comment lines (": keepalive") are skipped.
async function* readEvents(response) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) return;
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n?/g, "\n");
      let cut;
      while ((cut = buffer.indexOf("\n\n")) >= 0) {
        const block = buffer.slice(0, cut);
        buffer = buffer.slice(cut + 2);
        const data = block
          .split("\n")
          .filter((l) => l.startsWith("data:"))
          .map((l) => l.slice(l.startsWith("data: ") ? 6 : 5))
          .join("\n");
        if (data) yield JSON.parse(data);
      }
    }
  } finally {
    reader.cancel().catch(() => {}); // stop downloading if the caller gave up early
  }
}

// The conversation for the provider, oldest turns dropped to fit the server's limits.
function historyFor(messages) {
  const history = messages.map((m) => ({ role: m.role, content: m.provider }));
  const size = () => new TextEncoder().encode(JSON.stringify({ messages: history })).length;
  while (history.length > 1 && (history.length > MAX_HISTORY_MESSAGES || size() > MAX_HISTORY_BYTES)) {
    history.splice(0, 2); // a user message and its reply
  }
  return history;
}

async function send() {
  // NFC first, so a value matches the vault however it was typed (e.g. decomposed accents).
  const text = el.prompt.value.normalize("NFC");
  if (!redactor || state.busy || !text.trim()) return;
  state.busy = true; // before inference: a second tap during a slow redaction must not send twice
  const abort = (state.abort = new AbortController());
  const chatId = state.chatId;
  renderSendButton();
  showBanner("");
  let out;
  try {
    out = await redact(text);
    if (abort.signal.aborted) throw new DOMException("stopped", "AbortError");
  } catch (err) {
    state.busy = false;
    state.abort = null;
    renderSendButton();
    if (err.name === "AbortError") return; // stopped before sending: the draft is still there
    showBanner(err instanceof RedactionError ? err.message : `Model error: ${err.message}`);
    postTelemetry(
      errorEvent(err, { modelVersion: redactor.modelVersion, backend: perf.backend, nChars: Array.from(text).length }),
    );
    return;
  }
  const before = vault.clone(); // restored if this turn fails, so it leaves no trace
  const { text: provider, parts, nRecalled } = vault.pseudonymize(text, out.spans);
  const hidden = parts.filter((p) => p.entry).length;
  const user = {
    role: "user",
    provider,
    parts,
    meta: `${hidden} value${hidden === 1 ? "" : "s"} hidden${nRecalled ? ` (${nRecalled} from the vault)` : ""} · redacted in ${Math.round(out.latency_ms)} ms`,
  };
  const reply = { role: "assistant", provider: "", pending: true, meta: "waiting for the LLM…" };
  const draftSent = el.prompt.value;
  state.messages.push(user, reply);
  el.prompt.value = "";
  autoGrow();
  el.preview.hidden = true;
  el.composerMeta.textContent = "";
  renderAll();
  scrollToEnd(true);
  postTelemetry(telemetryEvent(out, { backend: perf.backend, threshold: redactor.threshold, wordSnap: redactor.wordSnap }));

  const history = historyFor(state.messages.filter((m) => m !== reply));
  const t0 = performance.now();
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(el.picker.value ? { messages: history, model: el.picker.value } : { messages: history }),
      signal: abort.signal,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      const err = new Error(body.error ?? `HTTP ${res.status}`);
      if (res.status === 429) err.rateLimited = body.retry_after ?? Number(res.headers.get("Retry-After"));
      throw err;
    }
    let first = null;
    let finished = false;
    let truncated = false;
    for await (const ev of readEvents(res)) {
      if (ev.error) throw new Error(ev.error);
      if (ev.done) {
        finished = true;
        break;
      }
      if (ev.truncated) truncated = true;
      if (ev.model) state.llmModel = ev.provider ? `${ev.model} · ${ev.provider}` : ev.model;
      if (ev.thinking && !reply.provider) {
        reply.meta = "thinking…";
        renderSoon(reply);
      }
      if (ev.delta) {
        if (first == null) first = performance.now() - t0;
        reply.provider += ev.delta;
        reply.meta = state.llmModel ?? "";
        renderSoon(reply);
      }
    }
    if (!finished) throw new Error("the connection closed before the reply finished");
    if (!reply.provider.trim()) throw new Error("the LLM returned an empty reply");
    const total = performance.now() - t0;
    perf.firstTokenMs.push(first ?? total);
    perf.replyMs.push(total);
    const restored = vault.restore(reply.provider).filter((p) => p.entry).length;
    reply.meta = [state.llmModel, truncated ? "cut short (length limit)" : null, restored ? `${restored} placeholder${restored === 1 ? "" : "s"} restored` : null, `${(total / 1000).toFixed(1)} s`]
      .filter(Boolean)
      .join(" · ");
    reply.pending = false;
  } catch (err) {
    if (state.chatId !== chatId) return; // "New chat" already cleared everything
    const stopped = err.name === "AbortError";
    if (stopped && reply.provider.trim()) {
      // Keep what arrived: the provider saw this exchange, so the history stays consistent.
      reply.pending = false;
      reply.meta = [state.llmModel, "stopped"].filter(Boolean).join(" · ");
    } else {
      // Undo the turn: the conversation sent next time must stay well formed, and the vault
      // must not keep placeholders the provider never answered.
      state.messages.splice(state.messages.indexOf(user), 2);
      user.node?.remove();
      reply.node?.remove();
      vault = before;
      if (!el.prompt.value.trim()) el.prompt.value = draftSent; // keep a newer draft if typed
      autoGrow();
      if (err.rateLimited) showBanner(`Slow down: this demo allows a few messages per minute. Try again in ${err.rateLimited} s.`);
      else if (!stopped) showBanner(`LLM error: ${err.message}`);
    }
  } finally {
    if (state.abort === abort) state.abort = null;
  }
  if (state.chatId === chatId) {
    state.busy = false;
    renderAll();
    renderPerf();
    scrollToEnd();
    updatePreview();
  }
}

function newChat() {
  stop(); // a reply in progress is abandoned
  state.chatId++;
  state.busy = false;
  for (const m of state.messages) m.node?.remove();
  state.messages = [];
  vault.clear();
  showBanner("");
  renderAll();
  updatePreview();
}

function setView(view) {
  state.view = view;
  document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.view === view)));
  renderAll();
}

// --- LLM picker: the server's allowlist (OPENROUTER_MODELS); the choice is remembered ---------

const PICKER_KEY = "chat-llm";

// "qwen/qwen3.8-27b:nitro" -> "Qwen3.8 27B · fast"; "…:free" -> "… · free".
function modelLabel(id) {
  const [path, variant] = id.split(":");
  const name = (path.split("/").pop() ?? path)
    .split("-")
    .map((w) => ({ gpt: "GPT", oss: "OSS" })[w] ?? (/^\d+(\.\d+)?[bm]$/i.test(w) ? w.toUpperCase() : w.charAt(0).toUpperCase() + w.slice(1)))
    .join(" ");
  const tag = { free: "free", nitro: "fast" }[variant];
  return tag ? `${name} · ${tag}` : name;
}

function setUpPicker(models) {
  if (models.length < 2) return; // nothing to choose: the server's default is used
  el.picker.innerHTML = models
    .map((m) => `<option value="${escapeHtml(m)}">${escapeHtml(modelLabel(m))}</option>`)
    .join("");
  let saved = null;
  try {
    saved = localStorage.getItem(PICKER_KEY);
  } catch {
    // storage blocked (private mode): the default is fine
  }
  if (saved && models.includes(saved)) el.picker.value = saved;
  el.picker.title = el.picker.value;
  el.picker.hidden = false;
}

el.picker.addEventListener("change", () => {
  el.picker.title = el.picker.value;
  try {
    localStorage.setItem(PICKER_KEY, el.picker.value);
  } catch {
    // not remembered, still used for this page
  }
});

// --- Start ----------------------------------------------------------------------------------

async function init() {
  renderPerf();
  const t0 = performance.now();
  try {
    const wanted = new URLSearchParams(location.search).get("backend");
    if (wanted) await tf.setBackend(wanted);
    await tf.ready();
    perf.backend = tf.getBackend();
    redactor = await loadBundle(tf, async (name) => {
      const res = await fetch(`/model/${name}`);
      if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
      return new Uint8Array(await res.arrayBuffer());
    });
    await redactor.redact("warm up"); // compile kernels before the first real prompt
    perf.loadS = (performance.now() - t0) / 1000;
    el.status.textContent = `${perf.backend} · ready in ${perf.loadS.toFixed(1)} s`;
    el.status.title = redactor.modelVersion;
    el.status.className = "status ready";
    el.footer.textContent = `Redaction model ${redactor.modelVersion}, threshold ${redactor.threshold}${redactor.wordSnap ? " + whole words" : ""}.`;
    renderPerf();
    const health = await fetch("/api/health").then((r) => r.json()).catch(() => ({}));
    setUpPicker(health.models ?? []);
    if (health.chat === false) showBanner("Chat is disabled on the server: set OPENROUTER_API_KEY in .env and restart `make serve`.");
    updatePreview();
  } catch (err) {
    el.status.textContent = "Model failed to load";
    el.status.className = "status failed";
    showBanner(err.message);
  }
}

el.prompt.addEventListener("input", schedulePreview);
el.prompt.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
    e.preventDefault();
    if (!state.busy) send(); // Enter never stops a reply: only the Stop button does
  }
});
el.composer.addEventListener("submit", (e) => {
  e.preventDefault();
  if (state.busy) stop();
  else send();
});
el.vaultRows.addEventListener("click", (e) => {
  const button = e.target.closest("[data-forget]");
  if (!button) return;
  vault.forget(button.dataset.forget, !button.hasAttribute("data-undo"));
  renderVault();
  updatePreview(); // "Sent as" reflects the change before the next send
});
el.newChat.addEventListener("click", newChat);
document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
document.querySelectorAll("[data-sample]").forEach((b) =>
  b.addEventListener("click", () => {
    el.prompt.value = SAMPLES[b.dataset.sample];
    schedulePreview();
    el.prompt.focus();
  }),
);
if (window.matchMedia("(min-width: 900px)").matches) $("vault-panel").open = true;
init();

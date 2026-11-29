// Web app: redact the prompt in the browser, "send" only the redacted text, report statistics.
import * as tf from "@tensorflow/tfjs";
import { errorEvent, loadBundle, RedactionError, telemetryEvent } from "./redactor.js";

const SAMPLES = {
  support:
    "I purchased a new television from your store on 2023-09-15. My name is Joseph Zarecki. " +
    "I can be reached at 727-360-0442 or via email at josephzarecki55@yahoo.com.",
  credentials:
    "The user name is daxaben_coder. The password is G9t$fR2mXk5. The VPN server address is " +
    "12.34.56.78. Can you help me configure the client?",
  medical:
    "Summarize this note: patient Maria Gonzalez, born 1984-07-02, MRN 4471-882-19, blood type " +
    "B+, works as a pharmacist in Tucson, Arizona. Insurance member ID HPB-55102938.",
  french:
    "Bonjour, je m'appelle Marie Tremblay. Mon NAS est 046 454 286 et j'habite au 1234 rue " +
    "Saint-Denis, Montréal (Québec) H2X 1Y4. Mon courriel est marie.tremblay@videotron.ca.",
};

const $ = (id) => document.getElementById(id);
const el = {
  status: $("model-status"),
  prompt: $("prompt"),
  count: $("char-count"),
  highlighted: $("highlighted"),
  threshold: $("threshold"),
  thresholdValue: $("threshold-value"),
  wordSnap: $("word-snap"),
  send: $("send"),
  preview: $("preview"),
  latency: $("latency"),
  error: $("error"),
  log: $("log"),
  telemetry: $("telemetry-json"),
  footer: $("footer-model"),
};

let redactor = null;
let backend = "unknown";
let latest = null; // { text, out } for the current prompt
let pending = null;

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

// Original text with detected PII highlighted (local only, never sent).
function renderHighlighted(text, spans) {
  const chars = Array.from(text);
  let html = "";
  let cursor = 0;
  for (const s of spans) {
    html += escapeHtml(chars.slice(cursor, s.start).join(""));
    const title = `${s.label} (score ${s.score.toFixed(2)})`;
    html += `<mark class="pii" title="${escapeHtml(title)}">${escapeHtml(chars.slice(s.start, s.end).join(""))}<span class="lbl">${escapeHtml(s.label)}</span></mark>`;
    cursor = s.end;
  }
  html += escapeHtml(chars.slice(cursor).join(""));
  return html;
}

// Redacted text with placeholders styled as tags.
function renderRedacted(redacted) {
  return escapeHtml(redacted).replace(/\[([A-Z_]+)\]/g, '<span class="tag">[$1]</span>');
}

function settings() {
  return { threshold: Number(el.threshold.value), wordSnap: el.wordSnap.checked };
}

function showError(message) {
  el.error.textContent = message;
  el.error.hidden = !message;
}

async function update() {
  const text = el.prompt.value;
  el.count.textContent = `${Array.from(text).length.toLocaleString()} characters`;
  if (!redactor) return;
  if (!text.trim()) {
    latest = null;
    el.highlighted.innerHTML = "";
    el.preview.textContent = "The redacted prompt appears here as you type.";
    el.preview.classList.add("placeholder-text");
    el.latency.textContent = "";
    el.send.disabled = true;
    showError("");
    return;
  }
  try {
    const out = await redactor.redact(text, settings());
    if (el.prompt.value !== text) return; // a newer edit is on its way
    latest = { text, out };
    el.highlighted.innerHTML = renderHighlighted(text, out.spans);
    el.preview.innerHTML = renderRedacted(out.redacted_text);
    el.preview.classList.remove("placeholder-text");
    el.latency.textContent = `${out.spans.length} redacted · ${out.latency_ms.toFixed(0)} ms · ${backend}`;
    el.send.disabled = false;
    showError("");
  } catch (err) {
    latest = { text, error: err };
    el.send.disabled = false; // sending reports the error (and sends nothing)
    showError(err instanceof RedactionError ? err.message : `Model error: ${err.message}`);
  }
}

function scheduleUpdate() {
  clearTimeout(pending);
  pending = setTimeout(update, 200);
}

async function postTelemetry(event) {
  el.telemetry.textContent = JSON.stringify(event, null, 2);
  try {
    const res = await fetch("/api/telemetry", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    });
    if (!res.ok) console.warn("telemetry rejected", await res.text());
  } catch (err) {
    console.warn("telemetry not sent", err); // monitoring must never block the user
  }
}

async function send() {
  await update();
  if (!latest) return;
  if (latest.error) {
    await postTelemetry(
      errorEvent(latest.error, {
        modelVersion: redactor.modelVersion,
        backend,
        nChars: Array.from(latest.text).length,
      }),
    );
    return;
  }
  const { out } = latest;
  const item = document.createElement("li");
  item.innerHTML = `${renderRedacted(out.redacted_text)}<span class="meta">${out.spans.length} spans redacted in ${out.latency_ms.toFixed(0)} ms before sending</span>`;
  el.log.prepend(item);
  await postTelemetry(telemetryEvent(out, { backend, ...settings() }));
  el.prompt.value = "";
  update();
}

async function init() {
  const t0 = performance.now();
  try {
    await tf.ready();
    backend = tf.getBackend();
    redactor = await loadBundle(tf, async (name) => {
      const res = await fetch(`/model/${name}`);
      if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
      return new Uint8Array(await res.arrayBuffer());
    });
    await redactor.redact("warm up"); // compile kernels before the first real prompt
    el.threshold.value = String(redactor.threshold);
    el.thresholdValue.value = redactor.threshold.toFixed(2);
    el.wordSnap.checked = redactor.wordSnap;
    const seconds = ((performance.now() - t0) / 1000).toFixed(1);
    el.status.textContent = `${redactor.modelVersion} · ${backend} · ready in ${seconds} s`;
    el.status.className = "status ready";
    el.footer.textContent = `Model ${redactor.modelVersion}, ${redactor.labels.length} PII types, window ${redactor.window} characters. Prompts never leave this page; telemetry carries statistics only.`;
    update();
  } catch (err) {
    el.status.textContent = "Model failed to load";
    el.status.className = "status failed";
    showError(err.message);
  }
}

el.prompt.addEventListener("input", scheduleUpdate);
el.threshold.addEventListener("input", () => {
  el.thresholdValue.value = Number(el.threshold.value).toFixed(2);
  scheduleUpdate();
});
el.wordSnap.addEventListener("change", update);
el.send.addEventListener("click", send);
document.querySelectorAll("[data-sample]").forEach((b) =>
  b.addEventListener("click", () => {
    el.prompt.value = SAMPLES[b.dataset.sample];
    update();
  }),
);
init();

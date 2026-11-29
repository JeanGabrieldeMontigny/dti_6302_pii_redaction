// End-to-end parity: the browser redactor (web/src/redactor.js, the code the web app runs) must
// return the same spans and redacted text as the Python reference redactor.
//
//   node web/scripts/e2e_parity.mjs artifacts/web_models/<model_version>
//
// The cases (text + Python output) are in parity_fixture.json under "e2e", written by the
// exporter. Spans must match exactly (start, end, label, in code points); scores within 1e-3
// (float32 vs float64 averaging); redacted text exactly. The telemetry statistics the browser
// would send must equal src/monitoring/profile.py:redaction_stats (the monitoring simulation and
// reference profiles rely on it).
import fs from "node:fs";
import path from "node:path";
import * as tf from "@tensorflow/tfjs";
import { loadBundle, telemetryEvent } from "../src/redactor.js";

const SCORE_TOLERANCE = 1e-3;

const close = (a, b, tol) => (a === null || b === null ? a === b : Math.abs(a - b) <= tol);

function sameStats(event, py) {
  const labels = (o) => JSON.stringify(Object.entries(o).sort());
  return (
    event.n_chars === py.n_chars &&
    event.n_windows === py.n_windows &&
    event.n_spans === py.n_spans &&
    event.low_conf_spans === py.low_conf_spans &&
    labels(event.label_counts) === labels(py.label_counts) &&
    close(event.unk_rate, py.unk_rate, 1e-4) &&
    close(event.redacted_char_rate, py.redacted_char_rate, 1e-4) &&
    close(event.mean_score, py.mean_score, SCORE_TOLERANCE)
  );
}

function sameSpans(a, b) {
  if (a.length !== b.length) return false;
  return a.every(
    (s, i) =>
      s.start === b[i].start &&
      s.end === b[i].end &&
      s.label === b[i].label &&
      Math.abs(s.score - b[i].score) <= SCORE_TOLERANCE,
  );
}

async function main() {
  const dir = process.argv[2];
  if (!dir) throw new Error("usage: node web/scripts/e2e_parity.mjs <exported model dir>");
  await tf.setBackend("cpu");
  const redactor = await loadBundle(tf, async (name) => fs.readFileSync(path.join(dir, name)));
  const { e2e } = JSON.parse(fs.readFileSync(path.join(dir, "parity_fixture.json"), "utf8"));

  const mismatches = [];
  let chars = 0;
  let ms = 0;
  for (const [i, c] of e2e.entries()) {
    const out = await redactor.redact(c.text);
    chars += out.stats.n_chars;
    ms += out.latency_ms;
    if (!sameSpans(out.spans, c.spans) || out.redacted_text !== c.redacted_text) {
      mismatches.push({ case: i, python: c.spans, javascript: out.spans });
    } else if (c.stats) {
      const event = telemetryEvent(out, { backend: "cpu", threshold: 0.5, wordSnap: false });
      if (!sameStats(event, c.stats)) mismatches.push({ case: i, python: c.stats, javascript: event });
    }
  }
  const result = {
    cases: e2e.length,
    identical: e2e.length - mismatches.length,
    chars,
    ms_per_1k_chars: chars ? (1000 * ms) / chars : 0,
    pass: mismatches.length === 0,
  };
  console.log(JSON.stringify(result));
  if (mismatches.length) {
    console.error(JSON.stringify(mismatches.slice(0, 3), null, 1));
    process.exit(1);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});

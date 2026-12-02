// In-browser PII redactor: text -> spans -> redacted text, with an exported TF.js model.
//
// JavaScript port of the Python reference path, which is the source of truth:
//   src/features/vocab.py   CharVocab.encode   (Unicode code points -> ids, unknown -> UNK)
//   src/features/encode.py  window_starts / make_windows / stitch
//   src/models/decode.py    decode             (threshold, B-tag splits, trim, word snap, label)
//   src/data/schema.py      redact             (typed placeholders, e.g. [FIRST_NAME])
//   src/serving/redactor.py Redactor.redact    (input contract, error codes, response shape)
// Every offset is in Unicode code points ("offset_unit": "codepoint"), like Python's str, so
// text is handled as Array.from(text), never with UTF-16 string indices.
// The end-to-end parity check (web/scripts/e2e_parity.mjs) compares this module with Python.

export const MAX_CHARS = 20000; // same limit as the Python redactor and data validation
export const PAD_ID = 0;
export const UNK_ID = 1;

export class RedactionError extends Error {
  constructor(code, message) {
    super(`${code}: ${message}`);
    this.code = code; // INVALID_TYPE | EMPTY_INPUT | INPUT_TOO_LONG
  }
}

// Python str.isspace(): bidirectional class WS/B/S or category Zs. Differs from JS \s on
// U+001C-U+001F and U+0085 (spaces in Python only) and U+FEFF (JS only).
const PY_SPACE = new Set([
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680, 0x2000,
  0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028,
  0x2029, 0x202f, 0x205f, 0x3000,
]);
export const isSpace = (ch) => PY_SPACE.has(ch.codePointAt(0));
// Python str.isalnum(): letters (L*) or numeric characters (N*).
const ALNUM = /^[\p{L}\p{N}]$/u;
export const isAlnum = (ch) => ALNUM.test(ch);

export const placeholder = (label) => `[${label.toUpperCase()}]`;

export function encode(chars, index) {
  const ids = new Int32Array(chars.length);
  for (let i = 0; i < chars.length; i++) ids[i] = index.get(chars[i].codePointAt(0)) ?? UNK_ID;
  return ids;
}

export function windowStarts(nChars, window, stride) {
  if (!(stride > 0 && stride <= window)) throw new Error("need 0 < stride <= window");
  if (nChars <= window) return [0];
  const starts = [];
  for (let s = 0; s < nChars - window; s += stride) starts.push(s);
  starts.push(nChars - window);
  return starts;
}

export function makeWindows(ids, window, stride) {
  const starts = windowStarts(ids.length, window, stride);
  const out = new Int32Array(starts.length * window).fill(PAD_ID);
  starts.forEach((start, row) => {
    const chunk = ids.subarray(start, start + window);
    out.set(chunk, row * window);
  });
  return { data: out, starts };
}

// probs: Float32Array of shape (nWindows, window, nTags). Returns (nChars, nTags), each character
// taking the window where it is most central.
export function stitch(probs, starts, nChars, window, nTags) {
  const out = new Float32Array(nChars * nTags);
  const best = new Int32Array(nChars).fill(-1);
  starts.forEach((start, w) => {
    const end = Math.min(start + window, nChars);
    for (let pos = start; pos < end; pos++) {
      const centrality = Math.min(pos - start, start + window - 1 - pos);
      if (centrality > best[pos]) {
        best[pos] = centrality;
        const src = (w * window + (pos - start)) * nTags;
        out.set(probs.subarray(src, src + nTags), pos * nTags);
      }
    }
  });
  return out;
}

// Mirrors src/models/decode.py. NumPy works in float32 there (1 - P(O) and the comparison with
// the threshold), hence Math.fround.
export function decode(chars, probs, labels, threshold, wordSnap) {
  const n = chars.length;
  const nTags = 1 + 2 * labels.length;
  const t = Math.fround(threshold);
  const pEntity = new Float32Array(n);
  const startsNew = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const row = i * nTags;
    pEntity[i] = Math.fround(1 - probs[row]);
    let bestTag = 0;
    for (let k = 1; k < nTags; k++) if (probs[row + k] > probs[row + bestTag]) bestTag = k;
    startsNew[i] = bestTag > 0 && (bestTag - 1) % 2 === 0 ? 1 : 0;
  }

  const runs = [];
  for (let i = 0; i < n; i++) {
    if (!(pEntity[i] >= t)) continue;
    const last = runs[runs.length - 1];
    if (last && last[1] === i && !startsNew[i]) last[1] = i + 1;
    else runs.push([i, i + 1]);
  }

  let spans = [];
  for (let [start, end] of runs) {
    while (start < end && isSpace(chars[start])) start++;
    while (end > start && isSpace(chars[end - 1])) end--;
    if (start < end) spans.push([start, end]);
  }

  if (wordSnap) {
    for (const span of spans) {
      while (span[0] > 0 && isAlnum(chars[span[0] - 1])) span[0]--;
      while (span[1] < n && isAlnum(chars[span[1]])) span[1]++;
    }
    spans.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const merged = [];
    for (const span of spans) {
      const last = merged[merged.length - 1];
      if (last && span[0] < last[1]) last[1] = Math.max(last[1], span[1]);
      else merged.push(span);
    }
    spans = merged;
  }

  return spans.map(([start, end]) => {
    const scores = new Float64Array(labels.length);
    let pSum = 0;
    for (let i = start; i < end; i++) {
      const row = i * nTags;
      for (let k = 0; k < labels.length; k++) {
        scores[k] += probs[row + 1 + 2 * k] + probs[row + 2 + 2 * k];
      }
      pSum += pEntity[i];
    }
    let k = 0;
    for (let j = 1; j < labels.length; j++) if (scores[j] > scores[k]) k = j;
    const score = Math.round((pSum / (end - start)) * 1e4) / 1e4;
    return { start, end, label: labels[k], score };
  });
}

export function applyRedaction(chars, spans) {
  const out = [];
  let cursor = 0;
  for (const s of [...spans].sort((a, b) => a.start - b.start)) {
    out.push(chars.slice(cursor, s.start).join(""), placeholder(s.label));
    cursor = s.end;
  }
  out.push(chars.slice(cursor).join(""));
  return out.join("");
}

export function validateInput(text) {
  if (typeof text !== "string") {
    throw new RedactionError("INVALID_TYPE", `text must be a string, got ${typeof text}`);
  }
  const chars = Array.from(text);
  if (!chars.some((c) => !isSpace(c))) throw new RedactionError("EMPTY_INPUT", "text is empty");
  if (chars.length > MAX_CHARS) {
    throw new RedactionError(
      "INPUT_TOO_LONG",
      `${chars.length.toLocaleString("en-US")} characters; the limit is ${MAX_CHARS.toLocaleString("en-US")}`,
    );
  }
  return chars;
}

export const LOW_CONFIDENCE = 0.7; // same as src/monitoring/telemetry.py

// Privacy-safe telemetry for one redaction (schema: src/monitoring/telemetry.py). Statistics
// only: never the prompt, span text or offsets.
export function telemetryEvent(out, { backend, threshold, wordSnap }) {
  const labelCounts = {};
  let redacted = 0;
  let scoreSum = 0;
  let low = 0;
  for (const s of out.spans) {
    labelCounts[s.label] = (labelCounts[s.label] ?? 0) + 1;
    redacted += s.end - s.start;
    scoreSum += s.score;
    if (s.score < LOW_CONFIDENCE) low++;
  }
  const n = out.stats.n_chars;
  return {
    schema_version: 1,
    event: "redaction",
    model_version: out.model_version,
    backend,
    latency_ms: out.latency_ms,
    n_chars: n,
    n_windows: out.stats.n_windows,
    unk_rate: Math.round(out.stats.unk_rate * 1e4) / 1e4,
    n_spans: out.spans.length,
    redacted_char_rate: n ? Math.round((redacted / n) * 1e4) / 1e4 : 0,
    mean_score: out.spans.length ? Math.round((scoreSum / out.spans.length) * 1e4) / 1e4 : null,
    low_conf_spans: low,
    label_counts: labelCounts,
    threshold,
    word_snap: wordSnap,
  };
}

export function errorEvent(err, { modelVersion, backend, nChars }) {
  return {
    schema_version: 1,
    event: "error",
    model_version: modelVersion,
    backend,
    n_chars: nChars,
    error_code: err instanceof RedactionError ? err.code : "MODEL_ERROR",
  };
}

// Load a TF.js layers model from model.json + weights (+ preprocessing.json), given a loader
// that returns a file's bytes (fetch in the browser, fs in Node).
export async function loadBundle(tf, readBytes) {
  const text = async (name) => new TextDecoder().decode(await readBytes(name));
  const modelJson = JSON.parse(await text("model.json"));
  const spec = JSON.parse(await text("preprocessing.json"));
  let card = null;
  try {
    card = JSON.parse(await text("model_card.json"));
  } catch {
    card = null;
  }
  const group = modelJson.weightsManifest[0];
  const bin = await readBytes(group.paths[0]);
  const weightData = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength);
  const model = await tf.loadLayersModel(
    tf.io.fromMemory({ modelTopology: modelJson.modelTopology, weightSpecs: group.weights, weightData }),
  );
  return new Redactor(tf, model, spec, card);
}

export class Redactor {
  constructor(tf, model, spec, card = null) {
    if (spec.format_version !== 1) throw new Error(`unsupported preprocessing format ${spec.format_version}`);
    if (spec.vocab.pad_id !== PAD_ID || spec.vocab.unk_id !== UNK_ID) throw new Error("unsupported vocabulary");
    this.tf = tf;
    this.model = model;
    this.spec = spec;
    this.labels = spec.labels;
    this.window = spec.window;
    this.stride = spec.stride;
    this.threshold = spec.decode.threshold;
    this.wordSnap = spec.decode.word_snap;
    this.modelVersion = card?.model_version ?? "unknown";
    this.index = new Map(spec.vocab.code_points.map((cp, i) => [cp, i + 2]));
  }

  // Per-character tag probabilities (nChars x nTags, flat) plus input statistics for monitoring.
  async probabilities(chars) {
    const ids = encode(chars, this.index);
    const { data, starts } = makeWindows(ids, this.window, this.stride);
    const nTags = 1 + 2 * this.labels.length;
    const input = this.tf.tensor2d(data, [starts.length, this.window], "int32");
    const output = this.model.predict(input);
    const flat = await output.data();
    input.dispose();
    output.dispose();
    let unk = 0;
    for (const id of ids) if (id === UNK_ID) unk++;
    return {
      probs: stitch(flat, starts, chars.length, this.window, nTags),
      unkRate: chars.length ? unk / chars.length : 0,
      nWindows: starts.length,
    };
  }

  // Same response shape as src/serving/redactor.py, plus `stats` for privacy-safe monitoring.
  async redact(text, { threshold, wordSnap } = {}) {
    const chars = validateInput(text);
    const t0 = performance.now();
    const { probs, unkRate, nWindows } = await this.probabilities(chars);
    const spans = decode(
      chars,
      probs,
      this.labels,
      threshold ?? this.threshold,
      wordSnap ?? this.wordSnap,
    );
    const latencyMs = performance.now() - t0;
    return {
      redacted_text: applyRedaction(chars, spans),
      spans,
      offset_unit: "codepoint",
      model_version: this.modelVersion,
      latency_ms: Math.round(latencyMs * 10) / 10,
      stats: { n_chars: chars.length, n_windows: nWindows, unk_rate: unkRate },
    };
  }
}

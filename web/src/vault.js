// Placeholder vault for the chat demo: PII value <-> numbered placeholder, kept in this page only.
//
// The redactor finds spans and labels them (e.g. last_name). Before a message goes to the LLM,
// each span becomes a numbered placeholder such as [LAST_NAME_1]. The number makes it
// reversible: the LLM is told to write placeholders back verbatim, and the browser swaps them
// for the real values before showing the reply. The same value always gets the same placeholder
// for the whole conversation, so the LLM can tell "Marie" from "Joseph".
//
// Values the vault already knows are also replaced when the model misses them (wholly or in
// part) in a later message: a value that was replaced once is not sent in clear again. When a
// known value and a detected span overlap, the union is replaced. This is a safety net, not a
// guarantee: a value the model never detects is sent as typed.
//
// "Forget" marks a value as not PII (a false positive such as "Bonjour"): from then on it is
// sent as typed, even when the model detects it again. Its placeholder is kept, so earlier
// replies that use it still display the value.
//
// Offsets are Unicode code points, like the redactor's spans (Array.from(text)). Callers pass
// NFC text (chat.js normalizes before redacting), so a value matches however it was typed.

// Labels may contain digits (ipv4, ipv6): [IPV4_1]. Lazy label + "_<n>]" splits off the number.
export const TOKEN_RE = /\[([A-Za-z][A-Za-z0-9_]*?)_(\d+)\]/g;
const MIN_RECALL_LENGTH = 2; // single characters would match everywhere
const WORD = /[\p{L}\p{N}]/u;

// Case-folded code points, one per input code point, so matches map back to offsets.
const foldChars = (chars) => chars.map((c) => c.toLowerCase());
const keyOf = (value) => foldChars(Array.from(value.normalize("NFC").trim())).join("\u0000");

export class Vault {
  constructor() {
    this.clear();
  }

  clear() {
    this.byValue = new Map(); // normalized value -> entry
    this.byToken = new Map(); // "LAST_NAME_1" -> entry
    this.counters = new Map(); // "LAST_NAME" -> last number used
    this.allowed = new Set(); // keys of forgotten values: sent as typed
  }

  // An independent copy (the live preview pseudonymizes without consuming numbers).
  clone() {
    const copy = new Vault();
    for (const e of this.byToken.values()) {
      const entry = { ...e };
      copy.byToken.set(entry.id, entry);
      copy.byValue.set(keyOf(entry.value), entry);
    }
    copy.counters = new Map(this.counters);
    copy.allowed = new Set(this.allowed);
    return copy;
  }

  get size() {
    return this.byToken.size;
  }

  entries() {
    return [...this.byToken.values()].map((e) => ({ ...e, forgotten: this.isForgotten(e.value) }));
  }

  isForgotten(value) {
    return this.allowed.has(keyOf(value));
  }

  // Send this placeholder's value as typed from now on (or hide it again with forget=false).
  forget(id, forget = true) {
    const entry = this.byToken.get(id);
    if (!entry) return;
    if (forget) this.allowed.add(keyOf(entry.value));
    else this.allowed.delete(keyOf(entry.value));
  }

  // The placeholder entry for a value, created on first sight.
  entryFor(label, value) {
    const key = keyOf(value);
    const known = this.byValue.get(key);
    if (known) return known;
    const base = label.toUpperCase();
    const n = (this.counters.get(base) ?? 0) + 1;
    this.counters.set(base, n);
    const id = `${base}_${n}`;
    const entry = { id, token: `[${id}]`, label, value: value.trim() };
    this.byValue.set(key, entry);
    this.byToken.set(id, entry);
    return entry;
  }

  // Every whole-word occurrence of a known value in `chars` (longest values first, no overlaps).
  recallSpans(chars) {
    const folded = foldChars(chars);
    const taken = new Uint8Array(chars.length);
    const found = [];
    const known = [...this.byToken.values()]
      .filter((entry) => !this.isForgotten(entry.value))
      .map((entry) => ({ needle: foldChars(Array.from(entry.value)), entry }))
      .filter(({ needle }) => needle.length >= MIN_RECALL_LENGTH)
      .sort((a, b) => b.needle.length - a.needle.length);
    for (const { needle, entry } of known) {
      for (let i = 0; i + needle.length <= chars.length; i++) {
        const end = i + needle.length;
        if (i > 0 && WORD.test(chars[i - 1]) && WORD.test(chars[i])) continue;
        if (end < chars.length && WORD.test(chars[end]) && WORD.test(chars[end - 1])) continue;
        let match = true;
        for (let k = 0; k < needle.length && match; k++) {
          if (taken[i + k] || folded[i + k] !== needle[k]) match = false;
        }
        if (!match) continue;
        taken.fill(1, i, end);
        found.push({ start: i, end, label: entry.label, score: 1, recalled: true, entry });
        i = end - 1;
      }
    }
    return found;
  }

  // Replace detected spans, and known values (even where the model missed them), with
  // placeholders. Overlapping spans are merged and replaced as one value.
  // Returns the text for the provider and the parts for display:
  // { text } for kept text, { text, entry, recalled, score } for a replaced value.
  pseudonymize(text, spans) {
    const chars = Array.from(text);
    const kept = spans.filter((s) => !this.isForgotten(chars.slice(s.start, s.end).join("")));
    const all = [...kept, ...this.recallSpans(chars)].sort(
      (a, b) => a.start - b.start || b.end - a.end,
    );
    const groups = [];
    for (const s of all) {
      const last = groups[groups.length - 1];
      if (last && s.start < last.end) {
        last.end = Math.max(last.end, s.end);
        last.members.push(s);
      } else {
        groups.push({ start: s.start, end: s.end, members: [s] });
      }
    }
    const parts = [];
    let cursor = 0;
    let nRecalled = 0;
    for (const g of groups) {
      if (g.start > cursor) parts.push({ text: chars.slice(cursor, g.start).join("") });
      const original = chars.slice(g.start, g.end).join("");
      const exact = g.members.find((m) => m.entry && m.start === g.start && m.end === g.end);
      const widest = g.members.reduce((a, b) => (b.end - b.start > a.end - a.start ? b : a));
      const entry = exact?.entry ?? this.entryFor(widest.label, original);
      const recalled = g.members.every((m) => m.recalled);
      if (recalled) nRecalled++;
      const score = Math.max(...g.members.map((m) => m.score ?? 1));
      parts.push({ text: original, entry, recalled, score });
      cursor = g.end;
    }
    if (cursor < chars.length) parts.push({ text: chars.slice(cursor).join("") });
    const provider = parts.map((p) => (p.entry ? p.entry.token : p.text)).join("");
    return { text: provider, parts, nRecalled };
  }

  // Split provider text (e.g. the LLM's reply) into parts, resolving known placeholders:
  // { text } for plain text, { text: token, entry } for a placeholder this vault knows.
  // Unknown placeholders stay as plain text. Tolerates lower case ([last_name_1]).
  restore(text) {
    const parts = [];
    let cursor = 0;
    for (const m of text.matchAll(TOKEN_RE)) {
      const entry = this.byToken.get(`${m[1].toUpperCase()}_${m[2]}`);
      if (!entry) continue;
      if (m.index > cursor) parts.push({ text: text.slice(cursor, m.index) });
      parts.push({ text: m[0], entry });
      cursor = m.index + m[0].length;
    }
    if (cursor < text.length) parts.push({ text: text.slice(cursor) });
    return parts;
  }

  restoreText(text) {
    return this.restore(text)
      .map((p) => (p.entry ? p.entry.value : p.text))
      .join("");
  }
}

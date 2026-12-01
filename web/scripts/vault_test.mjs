// Unit tests of the chat demo's placeholder vault (web/src/vault.js).
//
//   node --test web/scripts/vault_test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { Vault } from "../src/vault.js";

// Spans as the redactor returns them (code point offsets).
const span = (text, value, label, from = 0) => {
  const chars = Array.from(text);
  const start = Array.from(text.slice(0, text.indexOf(value, from))).length;
  return { start, end: start + Array.from(value).length, label, score: 0.9 };
};

test("numbered placeholders, one per distinct value", () => {
  const v = new Vault();
  const text = "Marie Tremblay wrote to Joseph and Marie.";
  const spans = [
    span(text, "Marie", "first_name"),
    span(text, "Tremblay", "last_name"),
    span(text, "Joseph", "first_name"),
    span(text, "Marie", "first_name", 20),
  ];
  const out = v.pseudonymize(text, spans);
  assert.equal(out.text, "[FIRST_NAME_1] [LAST_NAME_1] wrote to [FIRST_NAME_2] and [FIRST_NAME_1].");
  assert.equal(v.size, 3);
  assert.equal(out.parts.filter((p) => p.entry).length, 4);
});

test("the reply is restored, including lower case and unknown placeholders", () => {
  const v = new Vault();
  const text = "I'm Priya, email priya@x.ca";
  v.pseudonymize(text, [span(text, "Priya", "first_name"), span(text, "priya@x.ca", "email")]);
  const reply = "Hi [FIRST_NAME_1]! I'll write to [email_1], not [PHONE_NUMBER_1].";
  assert.equal(v.restoreText(reply), "Hi Priya! I'll write to priya@x.ca, not [PHONE_NUMBER_1].");
  const parts = v.restore(reply);
  assert.equal(parts.filter((p) => p.entry).length, 2);
});

test("values already in the vault are hidden even when the model misses them", () => {
  const v = new Vault();
  const first = "My name is Marie Tremblay.";
  v.pseudonymize(first, [span(first, "Tremblay", "last_name")]);
  const later = "Sign it TREMBLAY, not Tremblayville.";
  const out = v.pseudonymize(later, []); // the model found nothing this time
  assert.equal(out.text, "Sign it [LAST_NAME_1], not Tremblayville.");
  assert.equal(out.nRecalled, 1);
});

test("emoji and accents: offsets are code points", () => {
  const v = new Vault();
  const text = "🙂 Élodie Côté";
  const out = v.pseudonymize(text, [span(text, "Élodie", "first_name"), span(text, "Côté", "last_name")]);
  assert.equal(out.text, "🙂 [FIRST_NAME_1] [LAST_NAME_1]");
  assert.equal(v.restoreText(out.text), text);
});

test("clone does not consume numbers in the original", () => {
  const v = new Vault();
  const text = "Ask Joseph";
  v.pseudonymize(text, [span(text, "Joseph", "first_name")]);
  const draft = "And Maria";
  v.clone().pseudonymize(draft, [span(draft, "Maria", "first_name")]);
  assert.equal(v.size, 1);
  const out = v.pseudonymize(draft, [span(draft, "Maria", "first_name")]);
  assert.equal(out.text, "And [FIRST_NAME_2]");
});

test("a partly detected known value is still hidden whole", () => {
  const v = new Vault();
  const first = "I'm Marie Tremblay.";
  v.pseudonymize(first, [span(first, "Marie Tremblay", "last_name")]);
  const later = "Thanks, Marie Tremblay here again.";
  const out = v.pseudonymize(later, [span(later, "Marie", "first_name")]);
  assert.equal(out.text, "Thanks, [LAST_NAME_1] here again.");
  assert.ok(!out.text.includes("Tremblay"));
});

test("an overlap with no exact known value becomes one new placeholder", () => {
  const v = new Vault();
  const first = "Contact Tremblay.";
  v.pseudonymize(first, [span(first, "Tremblay", "last_name")]);
  const later = "Contact Marie-Tremblay Inc.";
  const out = v.pseudonymize(later, [span(later, "Marie-Trem", "company_name")]);
  assert.equal(out.text, "Contact [COMPANY_NAME_1] Inc.");
  assert.equal(v.restoreText(out.text), later);
});

test("labels with digits round trip (ipv4, ipv6)", () => {
  const v = new Vault();
  const text = "Server 10.1.2.3 and fe80::1";
  const out = v.pseudonymize(text, [span(text, "10.1.2.3", "ipv4"), span(text, "fe80::1", "ipv6")]);
  assert.equal(out.text, "Server [IPV4_1] and [IPV6_1]");
  assert.equal(v.restoreText("Use [IPV4_1], not [IPV6_1]."), "Use 10.1.2.3, not fe80::1.");
});

test("short known values are recalled as whole words only", () => {
  const v = new Vault();
  const first = "My name is Li.";
  v.pseudonymize(first, [span(first, "Li", "first_name")]);
  const out = v.pseudonymize("Li likes Lisbon and LI.", []);
  assert.equal(out.text, "[FIRST_NAME_1] likes Lisbon and [FIRST_NAME_1].");
});

test("a forgotten value is sent as typed, and old replies still restore", () => {
  const v = new Vault();
  const first = "Bonjour, je suis Marie.";
  const out1 = v.pseudonymize(first, [span(first, "Bonjour", "last_name"), span(first, "Marie", "first_name")]);
  assert.equal(out1.text, "[LAST_NAME_1], je suis [FIRST_NAME_1].");
  v.forget("LAST_NAME_1");
  const later = "Bonjour encore, Marie.";
  const out2 = v.pseudonymize(later, [span(later, "Bonjour", "last_name")]); // the model insists
  assert.equal(out2.text, "Bonjour encore, [FIRST_NAME_1].");
  assert.equal(v.restoreText("[LAST_NAME_1]!"), "Bonjour!");
  assert.ok(v.entries().find((e) => e.id === "LAST_NAME_1").forgotten);
  v.forget("LAST_NAME_1", false);
  assert.equal(v.pseudonymize("Bonjour", []).text, "[LAST_NAME_1]");
  assert.equal(v.clone().isForgotten("bonjour"), false);
});

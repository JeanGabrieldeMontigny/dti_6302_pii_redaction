// Browser latency benchmark: p50 / p95 time to redact real prompts with the deployed redactor.
//
//   node web/scripts/latency_bench.mjs http://127.0.0.1:8000 prompts.json [--gpu]
//
// Loads the served app's model with the same code the page uses (web/src/redactor.js + TF.js)
// inside Chromium, warms up, then times redactor.redact() on each prompt (validation documents,
// written by `python -m src.serving.latency`). --gpu asks Chromium for the machine's GPU (Metal on
// macOS); without it, WebGL runs on SwiftShader (software), a pessimistic low-end device.
import fs from "node:fs";
import { chromium } from "playwright";

async function main() {
  const [url, promptsFile, ...flags] = process.argv.slice(2);
  if (!url || !promptsFile) throw new Error("usage: latency_bench.mjs <url> <prompts.json> [--gpu]");
  const prompts = JSON.parse(fs.readFileSync(promptsFile, "utf8"));
  const gpu = flags.includes("--gpu");
  const args = gpu
    ? ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]
    : ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"];
  const browser = await chromium.launch({ args });
  const page = await browser.newPage();
  await page.goto(url);
  const result = await page.evaluate(async (texts) => {
    const tf = await import("@tensorflow/tfjs");
    const { loadBundle } = await import("/src/redactor.js");
    await tf.ready();
    const t0 = performance.now();
    const redactor = await loadBundle(tf, async (name) => {
      const res = await fetch(`/model/${name}`);
      return new Uint8Array(await res.arrayBuffer());
    });
    for (let i = 0; i < 3; i++) await redactor.redact(texts[i % texts.length]); // warm-up
    const loadMs = performance.now() - t0;
    const times = [];
    const chars = [];
    for (const text of texts) {
      const out = await redactor.redact(text);
      times.push(out.latency_ms);
      chars.push(out.stats.n_chars);
    }
    const sorted = [...times].sort((a, b) => a - b);
    const q = (p) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))];
    const gl = document.createElement("canvas").getContext("webgl2");
    const dbg = gl && gl.getExtension("WEBGL_debug_renderer_info");
    return {
      backend: tf.getBackend(),
      renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : "unknown",
      model_version: redactor.modelVersion,
      prompts: texts.length,
      chars_median: [...chars].sort((a, b) => a - b)[Math.floor(chars.length / 2)],
      load_and_warmup_ms: Math.round(loadMs),
      p50_ms: Math.round(q(0.5) * 10) / 10,
      p95_ms: Math.round(q(0.95) * 10) / 10,
      max_ms: Math.round(sorted[sorted.length - 1] * 10) / 10,
    };
  }, prompts);
  await browser.close();
  console.log(JSON.stringify({ gpu_requested: gpu, ...result }));
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});

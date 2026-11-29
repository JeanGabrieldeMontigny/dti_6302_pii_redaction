// Browser smoke test of the running web app (make serve), in headless Chromium.
//
//   node web/scripts/browser_smoke.mjs http://127.0.0.1:8000 [screenshot.png]
//
// Loads the page, waits for the model, redacts a sample prompt, sends it, and checks that the
// collector accepted the telemetry and that the telemetry contains none of the prompt's text.
// Needs `npm ci` + `npx playwright install chromium` in web/.
import { chromium } from "playwright";

const SECRET_BITS = ["Joseph", "Zarecki", "727-360-0442", "josephzarecki55"];

async function main() {
  const [url = "http://127.0.0.1:8000", screenshot] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: 1400, height: 950 } });
  const consoleErrors = [];
  page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text()));
  page.on("pageerror", (e) => consoleErrors.push(String(e)));

  const t0 = Date.now();
  await page.goto(url);
  await page.waitForSelector("#model-status.ready, #model-status.failed", { timeout: 120000 });
  const status = await page.textContent("#model-status");
  if (status.includes("failed")) throw new Error(`model failed to load: ${await page.textContent("#error")}`);
  const loadSeconds = (Date.now() - t0) / 1000;

  await page.click('[data-sample="support"]');
  await page.waitForFunction(() => document.querySelector("#preview .tag") !== null, null, { timeout: 60000 });
  const preview = await page.textContent("#preview");
  const latency = await page.textContent("#latency");

  const telemetryResponse = page.waitForResponse((r) => r.url().endsWith("/api/telemetry"));
  await page.click("#send");
  const response = await telemetryResponse;
  const sent = response.request().postData();
  await page.click("#telemetry summary");
  if (screenshot) {
    await page.click('[data-sample="french"]');
    await page.waitForTimeout(1500);
    await page.screenshot({ path: screenshot, fullPage: true });
  }
  await browser.close();

  const leaked = SECRET_BITS.filter((s) => preview.includes(s) || sent.includes(s));
  const result = {
    status: status.trim(),
    load_seconds: loadSeconds,
    latency: latency.trim(),
    preview: preview.trim(),
    telemetry_status: response.status(),
    telemetry: JSON.parse(sent),
    leaked,
    console_errors: consoleErrors,
    pass: response.status() === 202 && leaked.length === 0 && consoleErrors.length === 0,
  };
  console.log(JSON.stringify(result, null, 1));
  if (!result.pass) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});

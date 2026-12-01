// Browser smoke test of the chat demo (make serve, then /chat), in headless Chromium at phone size.
//
//   node web/scripts/chat_smoke.mjs http://127.0.0.1:8000 [--strict] [--screenshots DIR]
//
// Loads /chat, waits for the model, sends the "support" sample, waits for the streamed reply,
// and toggles between the user's and the provider's view. Reports what each view shows.
// --strict (needs a trained model) also requires that the sample's PII is hidden in the provider
// view and that the reply shows real values again in the user's view.
// Needs `npm ci` + `npx playwright install chromium` in web/.
import { chromium, devices } from "playwright";

const SECRET_BITS = ["Joseph", "Zarecki", "727-360-0442", "josephzarecki55"];

async function main() {
  const args = process.argv.slice(2);
  const url = (args.find((a) => a.startsWith("http")) ?? "http://127.0.0.1:8000").replace(/\/$/, "");
  const strict = args.includes("--strict");
  const shotDir = args.includes("--screenshots") ? args[args.indexOf("--screenshots") + 1] : null;

  const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const context = await browser.newContext({ ...devices["Pixel 7"] });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text()));
  page.on("pageerror", (e) => consoleErrors.push(String(e)));

  await page.goto(`${url}/chat`);
  await page.waitForSelector("#model-status.ready, #model-status.failed", { timeout: 120000 });
  const status = (await page.textContent("#model-status")).trim();
  if (status.includes("failed")) throw new Error(`model failed to load: ${await page.textContent("#banner")}`);

  await page.click('[data-sample="support"]');
  await page.waitForSelector("#preview:not([hidden])", { timeout: 60000 });
  const preview = (await page.textContent("#preview-text")).trim();

  const chatResponse = page.waitForResponse((r) => r.url().endsWith("/api/chat"));
  await page.click("#send");
  const sent = JSON.parse((await chatResponse).request().postData());
  await page.waitForSelector(".msg.assistant:not(.pending)", { timeout: 120000 });
  const banner = (await page.textContent("#banner")).trim();

  const read = async () => ({
    user: (await page.textContent(".msg.user .bubble")).trim(),
    reply: (await page.textContent(".msg.assistant .bubble")).trim(),
  });
  const userView = await read();
  if (shotDir) await page.screenshot({ path: `${shotDir}/chat_user_view.png`, fullPage: true });
  await page.click('[data-view="provider"]');
  const providerView = await read();
  if (shotDir) await page.screenshot({ path: `${shotDir}/chat_provider_view.png`, fullPage: true });
  const vaultSize = Number(await page.textContent("#vault-count"));
  const pageWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  const viewportWidth = page.viewportSize().width;
  await browser.close();

  const sentText = JSON.stringify(sent);
  const leaked = SECRET_BITS.filter((s) => sentText.includes(s) || providerView.user.includes(s));
  const checks = {
    reply_received: userView.reply.length > 0 && !banner,
    provider_view_matches_request: providerView.user === sent.messages.at(-1).content,
    no_horizontal_scroll: pageWidth <= viewportWidth,
    no_console_errors: consoleErrors.length === 0,
  };
  if (strict) {
    checks.nothing_leaked = leaked.length === 0;
    checks.placeholders_sent = /\[[A-Z_]+_\d+\]/.test(sent.messages.at(-1).content);
    checks.reply_restored = SECRET_BITS.some((s) => userView.reply.includes(s));
  }
  const result = {
    status,
    preview,
    sent: sent.messages.at(-1).content,
    user_view: userView,
    provider_view: providerView,
    vault_size: vaultSize,
    banner,
    leaked,
    console_errors: consoleErrors,
    checks,
    pass: Object.values(checks).every(Boolean),
  };
  console.log(JSON.stringify(result, null, 1));
  if (!result.pass) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(2);
});

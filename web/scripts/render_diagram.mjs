// Renders the README's architecture diagram (its first ```mermaid block) to a PNG with mermaid 11
// in headless Chromium (mermaid is loaded from jsDelivr, so this needs network access).
//
//   node web/scripts/render_diagram.mjs README.md reports/figures/architecture.png   (make diagram)
import fs from "node:fs";
import { chromium } from "playwright";
const [readme = "README.md", out = "reports/figures/architecture.png"] = process.argv.slice(2);
const src = fs.readFileSync(readme, "utf8").match(/```mermaid\n([\s\S]*?)```/)[1];
const html = `<!doctype html><html><body style="margin:0;background:white">
<pre class="mermaid">${src.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/&lt;br\/>/g, "<br/>")}</pre>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({ startOnLoad: false, theme: "default", flowchart: { htmlLabels: true } });
await mermaid.run(); window.done = true;
</script></body></html>`;
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 2400, height: 1400 } });
await page.setContent(html);
await page.waitForFunction(() => window.done === true, null, { timeout: 30000 });
const svg = await page.$("pre.mermaid svg");
await svg.screenshot({ path: out });
await browser.close();
console.log("wrote", out);

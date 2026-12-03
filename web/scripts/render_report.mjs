// Renders the project report (Markdown) to a PDF in headless Chromium. Markdown is converted with
// marked, loaded from jsDelivr, so this needs network access (like render_diagram.mjs).
//
//   node web/scripts/render_report.mjs reports/REPORT.md reports/REPORT.pdf   (make report)
//
// Layout rules: a caption is a paragraph that starts with an italic "Table n." or "Figure n.";
// the "Appendix" heading starts a new page; appendix section B (the architecture diagram) gets a
// landscape page of its own.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const [src = "reports/REPORT.md", out = "reports/REPORT.pdf"] = process.argv.slice(2);
const markdown = fs.readFileSync(src, "utf8");
const base = pathToFileURL(path.resolve(path.dirname(src)) + "/").href;

const css = `
@page { size: Letter; margin: 16mm 17mm; }
@page wide { size: Letter landscape; margin: 14mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 9.6pt;
       line-height: 1.38; color: #1d1d1f; }
h1 { font-size: 20pt; margin: 0 0 4pt; }
h2 { font-size: 13.5pt; margin: 16pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 11pt 0 3pt; }
h2, h3 { break-after: avoid; }
h2.appendix { break-before: page; }
.landscape { page: wide; }
p { margin: 4pt 0 6pt; }
ul { margin: 3pt 0 6pt; padding-left: 18pt; }
li { margin: 1pt 0; }
code { font-family: Menlo, monospace; font-size: 8.6pt; background: #f3f3f5; padding: 0 2px;
       border-radius: 2px; }
pre { background: #f6f6f8; padding: 6pt 8pt; line-height: 1.3; white-space: pre-wrap;
      border-radius: 3px; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 8pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 4pt 0 8pt; }
tr { break-inside: avoid; }
th, td { border: 1px solid #d4d4d8; padding: 2.5pt 5pt; vertical-align: top; }
th { background: #f0f0f3; text-align: left; }
img { max-width: 100%; display: block; margin: 6pt auto 2pt; break-inside: avoid; }
p.cap { font-size: 8.8pt; color: #444; margin-top: 2pt; }
p.cap:has(+ table) { break-after: avoid; }
hr { border: none; border-top: 1px solid #ccc; margin: 10pt 0; }
a { color: #1a4fb5; text-decoration: none; }
`;

const html = `<!doctype html><html><head><meta charset="utf-8"><base href="${base}">
<title>${path.basename(src, ".md")}</title><style>${css}</style></head><body>
<script type="module">
import { marked } from "https://cdn.jsdelivr.net/npm/marked@15/lib/marked.esm.js";
document.body.innerHTML = marked.parse(${JSON.stringify(markdown)});
for (const p of document.querySelectorAll("p")) {
  const first = p.firstElementChild;
  if (first && first.tagName === "EM" && p.firstChild === first && /^(Table|Figure) \\d+\\./.test(first.textContent))
    p.classList.add("cap");
}
const headings = [...document.querySelectorAll("h2, h3")];
headings.find((h) => h.tagName === "H2" && h.textContent.trim() === "Appendix")?.classList.add("appendix");
const b = headings.findIndex((h) => /^B\\. /.test(h.textContent));
if (b >= 0) {
  const wrap = document.createElement("div");
  wrap.className = "landscape";
  headings[b].before(wrap);
  for (let n = wrap.nextSibling; n && n !== headings[b + 1]; n = wrap.nextSibling) wrap.append(n);
}
await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
window.done = true;
</script></body></html>`;

// A file:// page, so the report's relative image paths resolve against its folder.
const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "report-")), "report.html");
fs.writeFileSync(tmp, html);
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(tmp).href);
await page.waitForFunction(() => window.done === true, null, { timeout: 30000 });
await page.pdf({
  path: out,
  preferCSSPageSize: true,
  displayHeaderFooter: true,
  headerTemplate: "<span></span>",
  footerTemplate:
    '<div style="font-size:8px;width:100%;text-align:center;color:#666">' +
    '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
});
await browser.close();
fs.rmSync(path.dirname(tmp), { recursive: true });
console.log("wrote", out);

// Renders the project report (Markdown) to a Word document with the docx library. It follows the
// layout rules of render_report.mjs, so the PDF and the .docx come from the same source.
//
//   node web/scripts/render_report_docx.mjs reports/REPORT.md reports/REPORT.docx   (make report)
//
// Supported Markdown: headings, paragraphs, bold, italics, inline code, links, bullet and numbered
// lists, tables (with column alignment), fenced code, horizontal rules, Markdown images and
// <img src alt width="NN%"> tags. A caption is a paragraph that starts with an italic "Table n."
// or "Figure n."; the "Appendix" heading starts a new page; appendix section B gets a landscape
// page of its own.
import fs from "node:fs";
import path from "node:path";
import {
  AlignmentType,
  BorderStyle,
  Document,
  ExternalHyperlink,
  Footer,
  HeadingLevel,
  ImageRun,
  LevelFormat,
  Packer,
  PageNumber,
  PageOrientation,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableRow,
  TextRun,
  WidthType,
} from "docx";
import { marked } from "marked";

const [src = "reports/REPORT.md", out = "reports/REPORT.docx"] = process.argv.slice(2);
const dir = path.dirname(src);
const tokens = marked.lexer(fs.readFileSync(src, "utf8"));

// US Letter, 0.75" margins. Sizes in DXA (1/1440"), images in pixels at 96 dpi.
const PAGE = { width: 12240, height: 15840 };
const MARGIN = 1080;
const TEXT_WIDTH = PAGE.width - 2 * MARGIN;
const WIDE_TEXT_WIDTH = PAGE.height - 2 * MARGIN;
const FONT = "Arial";
const MONO = "Courier New";
const GREY = "444444";
const BORDER = { style: BorderStyle.SINGLE, size: 4, color: "C8C8CC" };

const decode = (s) =>
  s
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");

// Inline tokens -> TextRun / ExternalHyperlink, carrying bold/italic/code down nested tokens.
function inline(toks, style = {}) {
  const runs = [];
  for (const t of toks ?? []) {
    switch (t.type) {
      case "strong":
        runs.push(...inline(t.tokens, { ...style, bold: true }));
        break;
      case "em":
        runs.push(...inline(t.tokens, { ...style, italics: true }));
        break;
      case "codespan":
        runs.push(new TextRun({ ...style, text: decode(t.text), font: MONO, size: (style.size ?? 21) - 2 }));
        break;
      case "link":
        runs.push(
          new ExternalHyperlink({
            link: t.href,
            children: inline(t.tokens, { ...style, color: "1A4FB5" }).map((r) => r),
          }),
        );
        break;
      case "br":
        runs.push(new TextRun({ ...style, break: 1 }));
        break;
      case "text":
      case "escape":
        if (t.tokens) runs.push(...inline(t.tokens, style));
        else runs.push(new TextRun({ ...style, text: decode(t.text).replace(/\n/g, " ") }));
        break;
      case "image":
        break; // images are handled at block level
      default:
        if (t.text) runs.push(new TextRun({ ...style, text: decode(t.text) }));
    }
  }
  return runs;
}

// PNG/JPEG pixel size, read from the file header.
function imageSize(buf) {
  if (buf.readUInt32BE(0) === 0x89504e47) return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
  for (let i = 2; i < buf.length; ) {
    const marker = buf.readUInt16BE(i);
    if (marker >= 0xffc0 && marker <= 0xffc3) return [buf.readUInt16BE(i + 7), buf.readUInt16BE(i + 5)];
    i += 2 + buf.readUInt16BE(i + 2);
  }
  throw new Error("unknown image format");
}

function image(file, widthShare, textWidth) {
  const data = fs.readFileSync(path.join(dir, file));
  const [w, h] = imageSize(data);
  const maxPx = (textWidth / 1440) * 96 * widthShare;
  const scale = Math.min(1, maxPx / w);
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    keepNext: true,
    spacing: { before: 120, after: 40 },
    children: [
      new ImageRun({
        type: path.extname(file).slice(1).replace("jpeg", "jpg"),
        data,
        transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
      }),
    ],
  });
}

const isCaption = (t) =>
  t.type === "paragraph" &&
  t.tokens?.[0]?.type === "em" &&
  /^(Table|Figure) \d+\./.test(t.tokens[0].text);

function table(t, textWidth) {
  const cols = t.header.length;
  // Column widths proportional to the longest cell text, with a floor so short columns stay legible.
  const lengths = Array.from({ length: cols }, (_, c) =>
    Math.max(6, ...[t.header, ...t.rows].map((r) => Math.min(60, r[c].text.length))),
  );
  const total = lengths.reduce((a, b) => a + b, 0);
  const widths = lengths.map((l) => Math.floor((textWidth * l) / total));
  widths[cols - 1] += textWidth - widths.reduce((a, b) => a + b, 0);
  const align = (c) => (t.align[c] === "right" ? AlignmentType.RIGHT : t.align[c] === "center" ? AlignmentType.CENTER : AlignmentType.LEFT);
  const row = (cells, header) =>
    new TableRow({
      tableHeader: header,
      cantSplit: true,
      children: cells.map(
        (cell, c) =>
          new TableCell({
            width: { size: widths[c], type: WidthType.DXA },
            borders: { top: BORDER, bottom: BORDER, left: BORDER, right: BORDER },
            shading: header ? { type: ShadingType.CLEAR, fill: "F0F0F3", color: "auto" } : undefined,
            margins: { top: 40, bottom: 40, left: 90, right: 90 },
            children: [
              new Paragraph({
                alignment: align(c),
                spacing: { before: 0, after: 0, line: 252 },
                children: inline(cell.tokens, { size: 17, bold: header || undefined }),
              }),
            ],
          }),
      ),
    });
  return new Table({
    width: { size: textWidth, type: WidthType.DXA },
    columnWidths: widths,
    rows: [row(t.header, true), ...t.rows.map((r) => row(r, false))],
  });
}

function list(t, level = 0) {
  const out = [];
  for (const item of t.items) {
    let first = true;
    for (const child of item.tokens) {
      if (child.type === "list") {
        out.push(...list(child, level + 1));
        continue;
      }
      out.push(
        new Paragraph({
          numbering: first ? { reference: t.ordered ? "numbers" : "bullets", level } : undefined,
          indent: first ? undefined : { left: 720 * (level + 1) },
          spacing: { before: 0, after: 60 },
          children: inline(child.tokens ?? [child]),
        }),
      );
      first = false;
    }
  }
  return out;
}

// Block tokens -> sections of children. Appendix B goes into a landscape section of its own.
const sections = [[]];
let wide = false;
let pageBreakNext = false;
for (let i = 0; i < tokens.length; i++) {
  const t = tokens[i];
  const textWidth = wide ? WIDE_TEXT_WIDTH : TEXT_WIDTH;
  const body = sections.at(-1);
  if (t.type === "heading") {
    const text = decode(t.text);
    if (t.depth === 3 && /^B\. /.test(text) && !wide) {
      wide = true;
      sections.push([]);
    } else if (t.depth <= 3 && wide) {
      wide = false;
      sections.push([]);
    }
    if (t.depth === 2 && text === "Appendix") pageBreakNext = true;
    const level = { 1: HeadingLevel.TITLE, 2: HeadingLevel.HEADING_1, 3: HeadingLevel.HEADING_2 }[t.depth] ?? HeadingLevel.HEADING_3;
    sections.at(-1).push(new Paragraph({ heading: level, pageBreakBefore: pageBreakNext, children: inline(t.tokens) }));
    pageBreakNext = false;
  } else if (t.type === "paragraph") {
    const only = t.tokens.filter((x) => !(x.type === "text" && !x.text.trim()));
    if (only.length === 1 && only[0].type === "image") {
      body.push(image(only[0].href, 1, textWidth));
    } else if (isCaption(t)) {
      const beforeTable = tokens.slice(i + 1).find((x) => x.type !== "space")?.type === "table";
      body.push(
        new Paragraph({
          keepNext: beforeTable,
          spacing: { before: beforeTable ? 160 : 40, after: beforeTable ? 80 : 200 },
          children: inline(t.tokens, { size: 18, color: GREY }),
        }),
      );
    } else {
      body.push(new Paragraph({ children: inline(t.tokens) }));
    }
  } else if (t.type === "html" && /<img\b/i.test(t.text)) {
    const attr = (name) => t.text.match(new RegExp(`${name}="([^"]*)"`, "i"))?.[1];
    const share = attr("width")?.endsWith("%") ? parseFloat(attr("width")) / 100 : 1;
    body.push(image(attr("src"), share, textWidth));
  } else if (t.type === "table") {
    body.push(table(t, textWidth));
    body.push(new Paragraph({ spacing: { before: 0, after: 80 }, children: [] }));
  } else if (t.type === "list") {
    body.push(...list(t));
  } else if (t.type === "code") {
    const lines = t.text.split("\n");
    lines.forEach((line, n) =>
      body.push(
        new Paragraph({
          keepLines: true,
          keepNext: n < lines.length - 1,
          shading: { type: ShadingType.CLEAR, fill: "F6F6F8", color: "auto" },
          spacing: { before: n === 0 ? 80 : 0, after: n === lines.length - 1 ? 160 : 0, line: 240 },
          indent: { left: 120, right: 120 },
          children: [new TextRun({ text: line || " ", font: MONO, size: 16 })],
        }),
      ),
    );
  } else if (t.type === "hr") {
    body.push(
      new Paragraph({
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "CCCCCC", space: 1 } },
        spacing: { before: 0, after: 200 },
        children: [],
      }),
    );
  }
}

const footer = new Footer({
  children: [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [
        new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "666666" }),
        new TextRun({ text: " / ", size: 16, color: "666666" }),
        new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "666666" }),
      ],
    }),
  ],
});

// Sections alternate portrait, landscape (appendix B), portrait.
const firstWide = tokens.findIndex((t) => t.type === "heading" && t.depth === 3 && /^B\. /.test(t.text));
const doc = new Document({
  title: decode(tokens.find((t) => t.type === "heading" && t.depth === 1)?.text ?? "Report"),
  styles: {
    default: { document: { run: { font: FONT, size: 21 }, paragraph: { spacing: { after: 120, line: 276 } } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 40, bold: true }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "CCCCCC", space: 2 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 23, bold: true }, paragraph: { spacing: { before: 220, after: 80 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 21, bold: true }, paragraph: { spacing: { before: 160, after: 60 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [0, 1, 2].map((level) => ({ level, format: LevelFormat.BULLET, text: ["•", "◦", "▪"][level], alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 * (level + 1) - 360, hanging: 280 } } } })) },
      { reference: "numbers", levels: [0, 1, 2].map((level) => ({ level, format: LevelFormat.DECIMAL, text: `%${level + 1}.`, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 * (level + 1) - 360, hanging: 280 } } } })) },
    ],
  },
  sections: sections.map((children, n) => {
    const landscape = firstWide >= 0 && n === 1;
    return {
      properties: {
        page: {
          size: { ...PAGE, orientation: landscape ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT },
          margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN },
        },
      },
      footers: { default: footer },
      children,
    };
  }),
});

fs.writeFileSync(out, await Packer.toBuffer(doc));
console.log("wrote", out);

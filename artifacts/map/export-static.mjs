import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "@playwright/test";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../..");
const sourceHtml = path.join(root, "runtime-logic-map.html");
const exportDir = path.join(root, "exports");
const buildDir = path.join(here, ".static-export");
const htmlExport = path.join(exportDir, "THE_COUNCIL_runtime_logic_map.html");
const pngExport = path.join(exportDir, "THE_COUNCIL_runtime_logic_map.png");
const pdfExport = path.join(exportDir, "THE_COUNCIL_runtime_logic_map.pdf");
const manifestExport = path.join(exportDir, "export-manifest.json");
const pngScale = 4;

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function sha256(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function pngDimensions(filePath) {
  const header = fs.readFileSync(filePath).subarray(0, 24);
  assert(
    header.subarray(0, 8).equals(
      Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    ),
    `${filePath} is not a PNG`,
  );
  return {
    width: header.readUInt32BE(16),
    height: header.readUInt32BE(20),
  };
}

function isolateSvgIds(svg, prefix) {
  const ids = [...svg.matchAll(/\bid="([^"]+)"/g)]
    .map((match) => match[1])
    .sort((left, right) => right.length - left.length);
  let isolated = svg;
  for (const id of ids) {
    const escaped = id.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    isolated = isolated.replaceAll(`id="${id}"`, `id="${prefix}-${id}"`);
    isolated = isolated.replace(new RegExp(`#${escaped}(?=[)"'])`, "g"), `#${prefix}-${id}`);
    isolated = isolated.replace(
      new RegExp(`(aria-labelledby=")${escaped}(")`, "g"),
      `$1${prefix}-${id}$2`,
    );
  }
  return isolated;
}

function buildPrintHtml(scenes) {
  const pages = scenes
    .map((scene, index) => {
      const svg = isolateSvgIds(
        scene.svg.replace(/^<\?xml[^>]*>\s*/, ""),
        `scene-${scene.index}`,
      );
      const isLast = index === scenes.length - 1;
      return `
        <section class="page${isLast ? " page--last" : ""}">
          <header class="page-head">
            <div>
              <div class="eyebrow">THE COUNCIL / INTELLIGENCE THROUGH DISAGREEMENT</div>
              <div class="title-row">
                <span class="folio">${scene.index}</span>
                <h1>${scene.title}</h1>
              </div>
              <p class="subtitle">${scene.desc}</p>
            </div>
            <div class="edition">
              RESEARCH LAB ATLAS<br>
              <span>STATIC FALLBACK · ${scene.order} / ${scenes.length}</span>
            </div>
          </header>
          <main class="diagram">${svg}</main>
          <footer class="page-foot">
            <span>静态兜底 · 交互式版本请直接打开 THE_COUNCIL_runtime_logic_map.html</span>
            <span>LOCAL · OFFLINE · NO EXTERNAL RESOURCES</span>
          </footer>
        </section>
      `;
    })
    .join("\n");
  return `<!doctype html>
    <html lang="zh-CN">
      <head>
        <meta charset="utf-8">
        <title>THE COUNCIL · 运行逻辑全景图（静态兜底）</title>
        <style>
          @page { size: A4 landscape; margin: 0; }
          * { box-sizing: border-box; }
          html, body { margin: 0; padding: 0; background: #f2eee5; color: #1b1d19; }
          body {
            font-family: "Avenir Next", "PingFang SC", "Hiragino Sans GB", sans-serif;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
          }
          .page {
            width: 297mm;
            height: 210mm;
            padding: 8mm 10mm 7mm;
            background: #f2eee5;
            break-after: page;
            page-break-after: always;
            overflow: hidden;
          }
          .page--last { break-after: auto; page-break-after: auto; }
          .page-head {
            height: 23mm;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 12mm;
            border-bottom: 0.35mm solid #b9b1a3;
            padding-bottom: 3mm;
          }
          .eyebrow {
            font-family: "SFMono-Regular", Menlo, monospace;
            font-size: 2.25mm;
            letter-spacing: 0.16em;
            color: #6c6c63;
            font-weight: 700;
            margin-bottom: 2mm;
          }
          .title-row { display: flex; align-items: baseline; gap: 2.5mm; }
          .folio {
            font-family: "SFMono-Regular", Menlo, monospace;
            font-size: 3.5mm;
            font-weight: 700;
            color: #6c2632;
          }
          h1 {
            font-family: "Iowan Old Style", Baskerville, "Songti SC", Georgia, serif;
            font-size: 6.5mm;
            line-height: 1;
            margin: 0;
            font-weight: 600;
          }
          .subtitle {
            margin: 2mm 0 0 0;
            font-size: 2.8mm;
            color: #66675f;
            max-width: 205mm;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
          }
          .edition {
            font-family: "SFMono-Regular", Menlo, monospace;
            font-size: 2.35mm;
            line-height: 1.55;
            letter-spacing: 0.12em;
            text-align: right;
            color: #5f625b;
            white-space: nowrap;
          }
          .edition span { color: #6c2632; }
          .diagram {
            width: 277mm;
            height: 155.3mm;
            margin-top: 4mm;
            border: 0.3mm solid #cfc7b9;
            background: #f7f3eb;
            overflow: hidden;
          }
          .diagram svg {
            width: 100%;
            height: 100%;
            display: block;
          }
          .page-foot {
            height: 10mm;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 10mm;
            font-family: "SFMono-Regular", Menlo, "PingFang SC", monospace;
            font-size: 2.25mm;
            letter-spacing: 0.07em;
            color: #77776e;
            padding-top: 2.5mm;
          }
        </style>
      </head>
      <body>${pages}</body>
    </html>`;
}

function ensureNoExternalSvgResources(svg, bucket) {
  const values = [...svg.matchAll(/(?:href|src)="([^"]+)"/g)].map(
    (match) => match[1],
  );
  for (const value of values) {
    if (!/^(data:|blob:|#)/.test(value)) bucket.push(value);
  }
}

fs.rmSync(exportDir, { recursive: true, force: true });
fs.rmSync(buildDir, { recursive: true, force: true });
fs.mkdirSync(exportDir, { recursive: true });
fs.mkdirSync(buildDir, { recursive: true });
fs.copyFileSync(sourceHtml, htmlExport);

const browser = await chromium.launch({ headless: true });
const runtimeChecks = {
  htmlIsSingleFile: false,
  interactiveSource: sourceHtml,
  tabsVisited: 0,
  nodeClickOpenedInspector: false,
  nodeHoverChangedStyle: false,
  pageScrollable: false,
  wheelScrollsPage: false,
  wheelLeavesZoomUnchanged: false,
  manualZoomControlsWork: false,
  traceHighlightsDiagram: false,
  externalRequests: [],
  consoleErrors: [],
  pageErrors: [],
};

try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    deviceScaleFactor: 1,
    acceptDownloads: true,
  });
  const page = await context.newPage();
  page.on("request", (request) => {
    const url = request.url();
    if (!/^(file:|data:|blob:)/.test(url)) runtimeChecks.externalRequests.push(url);
  });
  page.on("console", (message) => {
    if (message.type() === "error") runtimeChecks.consoleErrors.push(message.text());
  });
  page.on("pageerror", (error) => runtimeChecks.pageErrors.push(error.message));

  await page.goto(pathToFileURL(sourceHtml).href, { waitUntil: "load" });
  await page.locator(".tab").first().waitFor();
  await page.locator("#diagramSvg .ct-node").first().waitFor();
  const tabs = await page.locator(".tab").evaluateAll((items) =>
    items.map((item) => ({
      key: item.dataset.tab,
      label: item.textContent.trim(),
    })),
  );
  assert(tabs.length === 7, `Expected 7 scenes, found ${tabs.length}`);

  const layout = await page.evaluate(() => ({
    scrollHeight: document.documentElement.scrollHeight,
    clientHeight: document.documentElement.clientHeight,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  runtimeChecks.pageScrollable = layout.scrollHeight > layout.clientHeight + 20;
  assert(layout.scrollWidth <= layout.clientWidth, "Export page has horizontal overflow");

  await page.locator('.tab[data-tab="overview"]').click();
  const firstNode = page.locator("#diagramSvg .ct-node").first();
  await firstNode.waitFor();
  const hoverBefore = await firstNode.locator(".ct-surface").first().evaluate((element) => {
    const style = getComputedStyle(element);
    return `${style.stroke}|${style.strokeWidth}`;
  });
  await firstNode.hover();
  await page.waitForTimeout(160);
  const hoverAfter = await firstNode.locator(".ct-surface").first().evaluate((element) => {
    const style = getComputedStyle(element);
    return `${style.stroke}|${style.strokeWidth}`;
  });
  runtimeChecks.nodeHoverChangedStyle = hoverBefore !== hoverAfter;

  await firstNode.click();
  await page.locator("#inspector.is-open").waitFor();
  runtimeChecks.nodeClickOpenedInspector = true;
  await page.locator("#inspectorClose").click();
  await page.waitForTimeout(320);

  await page.locator("#traceToggle").click();
  await page.waitForTimeout(140);
  const trace = await page.evaluate(() => ({
    status: document.querySelector("#traceStatus").textContent,
    nodes: document.querySelectorAll("#diagramSvg .ct-node.is-trace").length,
    edges: document.querySelectorAll("#diagramSvg .ct-edge.is-trace").length,
  }));
  runtimeChecks.traceHighlightsDiagram =
    trace.status.startsWith("01 /") && trace.nodes === 1 && trace.edges > 0;
  await page.locator("#traceStop").click();

  await page.evaluate(() => window.scrollTo(0, 0));
  const beforeScroll = await page.evaluate(() => ({
    zoom: document.querySelector("#zoomReadout").textContent,
    transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
  }));
  const box = await page.locator("#canvasViewport").boundingBox();
  assert(box, "Canvas viewport has no bounding box");
  await page.mouse.move(820, Math.min(760, box.y + box.height / 2));
  await page.mouse.wheel(0, 600);
  await page.waitForTimeout(320);
  const afterScroll = await page.evaluate(() => ({
    y: window.scrollY,
    zoom: document.querySelector("#zoomReadout").textContent,
    transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
  }));
  runtimeChecks.wheelScrollsPage = afterScroll.y > 20;
  runtimeChecks.wheelLeavesZoomUnchanged =
    afterScroll.zoom === beforeScroll.zoom &&
    afterScroll.transform === beforeScroll.transform;

  await page.evaluate(() => window.scrollTo(0, 0));
  await page.locator("#zoomIn").click();
  await page.waitForTimeout(100);
  const zoomedIn = (await page.locator("#zoomReadout").textContent()) === "120%";
  const zoomedTransform = await page.locator("#ctCamera").getAttribute("transform");
  await page.locator("#fitView").click();
  await page.waitForTimeout(100);
  const zoomedOut = (await page.locator("#zoomReadout").textContent()) === "100%";
  runtimeChecks.manualZoomControlsWork =
    zoomedIn && zoomedOut && Boolean(zoomedTransform && zoomedTransform.includes("scale(1.2"));

  const scenes = [];
  for (let index = 0; index < tabs.length; index += 1) {
    const tab = tabs[index];
    await page.locator(`.tab[data-tab="${tab.key}"]`).click();
    await page.waitForFunction(
      (key) =>
        document.querySelector(`.tab[data-tab="${key}"]`)?.getAttribute("aria-selected") ===
        "true",
      tab.key,
    );
    await page.waitForTimeout(100);
    const title = (await page.locator("#diagramTitle").textContent())?.trim() || tab.label;
    const desc = (await page.locator("#diagramDesc").textContent())?.trim() || "";
    const nodeCount = await page.locator("#diagramSvg .ct-node").count();
    const edgeCount = await page.locator("#diagramSvg .ct-edge").count();
    assert(nodeCount > 0, `${tab.key}: no nodes rendered`);
    assert(edgeCount > 0, `${tab.key}: no edges rendered`);

    const downloadPromise = page.waitForEvent("download");
    await page.locator("#exportSvg").click();
    const download = await downloadPromise;
    const svgPath = path.join(buildDir, `${String(index + 1).padStart(2, "0")}-${tab.key}.svg`);
    await download.saveAs(svgPath);
    const svg = fs.readFileSync(svgPath, "utf8");
    assert(svg.startsWith("<?xml"), `${tab.key}: invalid SVG export`);
    assert(svg.includes('viewBox="0 0 1320 740"'), `${tab.key}: unexpected SVG viewBox`);
    assert(svg.includes("data-node="), `${tab.key}: exported SVG contains no nodes`);
    assert(svg.includes("data-edge="), `${tab.key}: exported SVG contains no edges`);
    assert(!svg.includes("<script"), `${tab.key}: exported SVG contains a script`);
    ensureNoExternalSvgResources(svg, runtimeChecks.externalRequests);
    scenes.push({
      key: tab.key,
      label: tab.label,
      title,
      desc,
      svg,
      order: String(index + 1).padStart(2, "0"),
      index: String(index + 1).padStart(2, "0"),
    });
  }
  runtimeChecks.tabsVisited = scenes.length;
  await context.close();

  const pngContext = await browser.newContext({
    viewport: { width: 1400, height: 820 },
    deviceScaleFactor: pngScale,
  });
  const pngPage = await pngContext.newPage();
  const overviewSvg = scenes
    .find((scene) => scene.key === "overview")
    .svg.replace(/^<\?xml[^>]*>\s*/, "");
  await pngPage.setContent(
    `<!doctype html><html><head><style>
      html,body{margin:0;padding:0;background:#f7f3eb}
      svg{display:block;width:1320px;height:740px}
    </style></head><body>${overviewSvg}</body></html>`,
    { waitUntil: "load" },
  );
  await pngPage.locator("#diagramSvg").waitFor();
  await pngPage.locator("#diagramSvg").screenshot({ path: pngExport });
  await pngContext.close();

  const pdfContext = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    deviceScaleFactor: 1,
  });
  const pdfPage = await pdfContext.newPage();
  await pdfPage.setContent(buildPrintHtml(scenes), { waitUntil: "load" });
  await pdfPage.locator(".page").first().waitFor();
  await pdfPage.emulateMedia({ media: "print" });
  await pdfPage.pdf({
    path: pdfExport,
    format: "A4",
    landscape: true,
    printBackground: true,
    preferCSSPageSize: true,
  });
  await pdfContext.close();
} finally {
  await browser.close();
}

const htmlText = fs.readFileSync(htmlExport, "utf8");
const externalHtmlRefs = [
  ...htmlText.matchAll(
    /<(?:script|link|img|iframe|source)\b[^>]*(?:src|href)="([^"]+)"/gi,
  ),
]
  .map((match) => match[1])
  .filter((url) => !/^(data:|blob:|#)/.test(url));
const inlineStyles = [...htmlText.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)]
  .map((match) => match[1])
  .join("\n");
const cssExternalUrls = [...inlineStyles.matchAll(/url\((["']?)([^)"']+)\1\)/gi)]
  .map((match) => match[2])
  .filter((url) => !/^(data:|blob:|#)/.test(url));
const importRules = [...inlineStyles.matchAll(/@import\b/gi)].length;
runtimeChecks.htmlIsSingleFile =
  externalHtmlRefs.length === 0 && cssExternalUrls.length === 0 && importRules === 0;

assert(runtimeChecks.htmlIsSingleFile, "Exported HTML still contains external resource references");
assert(runtimeChecks.tabsVisited === 7, "Not all seven scenes were exported");
assert(runtimeChecks.nodeClickOpenedInspector, "Node click did not open the inspector");
assert(runtimeChecks.nodeHoverChangedStyle, "Node hover did not change the interactive style");
assert(runtimeChecks.pageScrollable, "The panorama page is not vertically scrollable");
assert(runtimeChecks.wheelScrollsPage, "Mouse wheel did not scroll the page");
assert(runtimeChecks.wheelLeavesZoomUnchanged, "Mouse wheel changed the diagram zoom");
assert(runtimeChecks.manualZoomControlsWork, "Explicit zoom controls did not work");
assert(runtimeChecks.traceHighlightsDiagram, "Trace playback did not highlight the diagram");
assert(runtimeChecks.externalRequests.length === 0, "The export process made external requests");
assert(runtimeChecks.consoleErrors.length === 0, "Console errors occurred during export");
assert(runtimeChecks.pageErrors.length === 0, "Page errors occurred during export");

const dimensions = pngDimensions(pngExport);
assert(
  dimensions.width === 5280 && dimensions.height === 2960,
  `Unexpected PNG size: ${dimensions.width}×${dimensions.height}`,
);
const pdfBuffer = fs.readFileSync(pdfExport);
assert(pdfBuffer.subarray(0, 5).toString() === "%PDF-", "PDF header is invalid");

const manifest = {
  generated_at: new Date().toISOString(),
  source: {
    file: "runtime-logic-map.html",
    bytes: fs.statSync(sourceHtml).size,
    sha256: sha256(sourceHtml),
  },
  exports: {
    html: {
      file: "THE_COUNCIL_runtime_logic_map.html",
      bytes: fs.statSync(htmlExport).size,
      sha256: sha256(htmlExport),
      standalone: runtimeChecks.htmlIsSingleFile,
      inline_css_js_and_svg: true,
      external_resource_references: 0,
      layout: "panorama",
      page_scroll: "native-browser-scroll",
      wheel_zoom_disabled: runtimeChecks.wheelLeavesZoomUnchanged,
      manual_zoom_controls_kept: runtimeChecks.manualZoomControlsWork,
    },
    png: {
      file: "THE_COUNCIL_runtime_logic_map.png",
      bytes: fs.statSync(pngExport).size,
      sha256: sha256(pngExport),
      width: dimensions.width,
      height: dimensions.height,
      scale: `${pngScale}× overview scene`,
    },
    pdf: {
      file: "THE_COUNCIL_runtime_logic_map.pdf",
      bytes: fs.statSync(pdfExport).size,
      sha256: sha256(pdfExport),
      pages: 7,
      format: "A4 landscape",
      scenes: ["overview", "loop", "agents", "providers", "personal", "data", "theory"],
    },
  },
  runtime_checks: runtimeChecks,
};
fs.writeFileSync(manifestExport, `${JSON.stringify(manifest, null, 2)}\n`, "utf8");

console.log(
  JSON.stringify(
    {
      ok: true,
      html: htmlExport,
      png: pngExport,
      pdf: pdfExport,
      manifest: manifestExport,
      pngDimensions: dimensions,
      pdfPages: 7,
      checks: runtimeChecks,
    },
    null,
    2,
  ),
);

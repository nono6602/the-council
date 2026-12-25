import { chromium, webkit } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const target = pathToFileURL(path.join(project, "runtime-logic-map.html")).href;
const outDir = path.join(project, "artifacts/map");
const viewports = [
  { name: "desktop-1440", width: 1440, height: 1000 },
  { name: "laptop-1280", width: 1280, height: 800 },
  { name: "tablet-1024", width: 1024, height: 768 },
  { name: "mobile-390", width: 390, height: 844 },
];
const expectedScenes = [
  { key: "overview", nodes: 23, edges: 19 },
  { key: "loop", nodes: 10, edges: 10 },
  { key: "agents", nodes: 18, edges: 16 },
  { key: "providers", nodes: 18, edges: 13 },
  { key: "personal", nodes: 14, edges: 13 },
  { key: "data", nodes: 23, edges: 19 },
  { key: "theory", nodes: 16, edges: 16 },
];

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function readScene(page, label) {
  const state = await page.evaluate(() => {
    const doc = document.documentElement;
    const svg = document.querySelector("#diagramSvg");
    const viewport = document.querySelector("#canvasViewport");
    const nodes = [...svg.querySelectorAll(".ct-node")];
    const nodeIds = nodes.map((node) => node.dataset.node);
    const duplicates = nodeIds.filter((id, index) => nodeIds.indexOf(id) !== index);
    const edges = [...svg.querySelectorAll(".ct-edge")].map((edge) => ({
      id: edge.dataset.edge,
      from: edge.parentElement?.dataset.from,
      to: edge.parentElement?.dataset.to,
    }));
    const danglingEdges = edges.filter(
      (edge) => !nodeIds.includes(edge.from) || !nodeIds.includes(edge.to),
    );
    const svgRect = svg.getBoundingClientRect();
    const viewportRect = viewport.getBoundingClientRect();
    const text = [...svg.querySelectorAll("text")]
      .map((element) => element.textContent)
      .join(" ");
    return {
      active: document.querySelector('.tab[aria-selected="true"]')?.dataset.tab,
      heading: document.querySelector("#diagramTitle").textContent,
      tabs: document.querySelectorAll(".tab").length,
      nodes: nodes.length,
      edges: edges.length,
      nodeIds,
      duplicates: [...new Set(duplicates)],
      danglingEdges,
      scrollWidth: doc.scrollWidth,
      clientWidth: doc.clientWidth,
      scrollHeight: doc.scrollHeight,
      clientHeight: doc.clientHeight,
      viewportWidth: viewportRect.width,
      viewportHeight: viewportRect.height,
      viewportClientWidth: viewport.clientWidth,
      viewportScrollWidth: viewport.scrollWidth,
      svgWidth: svgRect.width,
      svgHeight: svgRect.height,
      zoom: document.querySelector("#zoomReadout").textContent,
      cameraTransform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
      text,
    };
  });
  assert(state.active, `${label}: no selected tab`);
  assert(state.tabs === 7, `${label}: expected 7 tabs, got ${state.tabs}`);
  assert(state.nodes > 0, `${label}: no SVG nodes`);
  assert(state.edges > 0, `${label}: no SVG edges`);
  assert(
    state.scrollWidth <= state.clientWidth,
    `${label}: horizontal page overflow ${state.scrollWidth} > ${state.clientWidth}`,
  );
  assert(
    state.scrollHeight > state.clientHeight + 20,
    `${label}: page should scroll vertically (${state.scrollHeight} vs ${state.clientHeight})`,
  );
  assert(
    state.viewportHeight >= state.svgHeight - 1,
    `${label}: SVG is vertically clipped (${state.svgHeight} > ${state.viewportHeight})`,
  );
  assert(
    Math.abs(state.viewportWidth - state.svgWidth) <= 1 ||
      state.viewportScrollWidth > state.viewportClientWidth,
    `${label}: map width does not fit its horizontal scroller`,
  );
  assert(state.duplicates.length === 0, `${label}: duplicate nodes ${state.duplicates.join(", ")}`);
  assert(
    state.danglingEdges.length === 0,
    `${label}: dangling edges ${JSON.stringify(state.danglingEdges)}`,
  );
  return state;
}

async function performPageScroll(page, browserName, viewport) {
  const input = browserName === "chromium" ? "mouse-wheel" : "keyboard-page-down";
  if (browserName === "chromium") {
    const box = await page.locator("#canvasViewport").boundingBox();
    assert(box, "canvas viewport has no bounding box");
    const mapY = Math.min(viewport.height - 80, Math.max(160, box.y + box.height / 2));
    await page.mouse.move(viewport.width * 0.58, mapY);
    await page.mouse.wheel(0, 600);
    await page.waitForTimeout(320);
  } else {
    await page.evaluate(() => {
      document.activeElement?.blur();
      document.body.tabIndex = -1;
      document.body.focus();
    });
    await page.keyboard.press("PageDown");
    await page.waitForTimeout(320);
  }
  return input;
}

async function runBrowser(browserType, browserName) {
  const browser = await browserType.launch({ headless: true });
  const results = [];

  for (const viewport of viewports) {
    const context = await browser.newContext({
      viewport: { width: viewport.width, height: viewport.height },
      acceptDownloads: true,
    });
    const page = await context.newPage();
    const errors = [];
    const externalRequests = [];
    page.on("console", (message) => {
      if (message.type() === "error") errors.push(`console: ${message.text()}`);
    });
    page.on("pageerror", (error) => errors.push(`pageerror: ${error.message}`));
    page.on("request", (request) => {
      const url = request.url();
      if (!url.startsWith("file:") && !url.startsWith("data:") && !url.startsWith("blob:")) {
        externalRequests.push(url);
      }
    });

    const label = `${browserName}/${viewport.name}`;
    await page.goto(target, { waitUntil: "load" });
    await page.locator("#diagramSvg .ct-node").first().waitFor();
    const initial = await readScene(page, `${label}/initial`);
    assert(initial.nodes === 23 && initial.edges === 19, `${label}: wrong overview counts`);
    assert(initial.active === "overview", `${label}: initial tab is not overview`);
    assert(initial.zoom === "100%", `${label}: initial zoom is ${initial.zoom}`);

    await page.screenshot({
      path: path.join(outDir, `${browserName}-${viewport.name}-overview.png`),
      fullPage: true,
    });

    let mobileHorizontalScroll = null;
    if (viewport.name === "mobile-390") {
      mobileHorizontalScroll = await page.evaluate(() => ({
        clientWidth: document.querySelector("#canvasViewport").clientWidth,
        scrollWidth: document.querySelector("#canvasViewport").scrollWidth,
      }));
      assert(
        mobileHorizontalScroll.scrollWidth > mobileHorizontalScroll.clientWidth + 400,
        `${label}: mobile poster should use internal horizontal scrolling instead of shrinking`,
      );
      await page.locator("#canvasViewport").evaluate((element) => {
        element.scrollLeft = 420;
      });
      await page.waitForTimeout(100);
      mobileHorizontalScroll.scrollLeft = await page
        .locator("#canvasViewport")
        .evaluate((element) => element.scrollLeft);
      assert(mobileHorizontalScroll.scrollLeft > 300, `${label}: mobile horizontal scroll failed`);
      await page.screenshot({
        path: path.join(outDir, `${browserName}-${viewport.name}-horizontal.png`),
        fullPage: true,
      });
      await page.locator("#canvasViewport").evaluate((element) => {
        element.scrollLeft = 0;
      });
    } else {
      assert(
        initial.viewportScrollWidth <= initial.viewportClientWidth + 1,
        `${label}: desktop poster should fit width without horizontal overflow`,
      );
    }

    await page.locator('.tab[data-tab="overview"]').focus();
    await page.keyboard.press("ArrowRight");
    await page.waitForTimeout(100);
    assert(
      (await page.locator('.tab[aria-selected="true"]').getAttribute("data-tab")) === "loop",
      `${label}: ArrowRight did not switch to loop`,
    );
    await page.keyboard.press("Home");
    await page.waitForTimeout(100);
    assert(
      (await page.locator('.tab[aria-selected="true"]').getAttribute("data-tab")) === "overview",
      `${label}: Home did not return to overview`,
    );

    const sceneSummaries = [];
    for (const expected of expectedScenes) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.locator(`.tab[data-tab="${expected.key}"]`).click();
      await page.waitForFunction(
        (key) =>
          document.querySelector(`.tab[data-tab="${key}"]`)?.getAttribute("aria-selected") ===
          "true",
        expected.key,
      );
      await page.waitForTimeout(100);
      const state = await readScene(page, `${label}/${expected.key}`);
      assert(state.active === expected.key, `${label}/${expected.key}: wrong active tab`);
      assert(
        state.nodes === expected.nodes,
        `${label}/${expected.key}: expected ${expected.nodes} nodes, got ${state.nodes}`,
      );
      assert(
        state.edges === expected.edges,
        `${label}/${expected.key}: expected ${expected.edges} edges, got ${state.edges}`,
      );
      assert(state.zoom === "100%", `${label}/${expected.key}: default zoom is not 100%`);

      if (expected.key === "theory") {
        const requiredConcepts = [
          "AI Agent",
          "Autonomy",
          "Reactivity",
          "Proactivity",
          "Social Ability",
          "Delegation",
          "Collaboration",
          "Human Agency",
          "Agentic Loop",
          "Plan",
          "Research",
          "Draft & Criticize",
          "Refine",
          "Not Implemented / Unverified",
          "no external search",
          "no tool execution",
          "no long-term memory",
        ];
        const normalized = state.text.replace(/\s+/g, " ");
        for (const concept of requiredConcepts) {
          assert(
            normalized.includes(concept),
            `${label}/theory: missing concept ${concept}`,
          );
        }
      }

      if (
        (browserName === "chromium" && ["desktop-1440", "mobile-390"].includes(viewport.name)) ||
        (browserName === "webkit" && viewport.name === "desktop-1440") ||
        (browserName === "chromium" && viewport.name === "laptop-1280" && expected.key === "overview")
      ) {
        await page.screenshot({
          path: path.join(outDir, `${browserName}-${viewport.name}-${expected.key}.png`),
          fullPage: true,
        });
      }

      await page.locator("#traceToggle").click();
      await page.waitForTimeout(130);
      const trace = await page.evaluate(() => ({
        status: document.querySelector("#traceStatus").textContent,
        activeNodes: document.querySelectorAll("#diagramSvg .ct-node.is-trace").length,
        activeEdges: document.querySelectorAll("#diagramSvg .ct-edge.is-trace").length,
        tracingClass: document.querySelector("#diagramSvg").classList.contains("is-tracing"),
      }));
      assert(trace.status.startsWith("01 /"), `${label}/${expected.key}: trace did not start at 01`);
      assert(trace.activeNodes === 1, `${label}/${expected.key}: trace node missing`);
      assert(trace.activeEdges > 0, `${label}/${expected.key}: trace edges missing`);
      assert(trace.tracingClass, `${label}/${expected.key}: trace dimming class missing`);
      await page.locator("#traceToggle").click();
      await page.waitForTimeout(60);
      assert(
        (await page.locator("#traceStatus").textContent()).includes("暂停"),
        `${label}/${expected.key}: trace did not pause`,
      );
      await page.locator("#traceStop").click();
      await page.waitForTimeout(60);
      const stopped = await page.evaluate(() => ({
        status: document.querySelector("#traceStatus").textContent,
        activeNodes: document.querySelectorAll("#diagramSvg .ct-node.is-trace").length,
        activeEdges: document.querySelectorAll("#diagramSvg .ct-edge.is-trace").length,
      }));
      assert(stopped.status.includes("停止"), `${label}/${expected.key}: trace did not stop`);
      assert(
        stopped.activeNodes === 0 && stopped.activeEdges === 0,
        `${label}/${expected.key}: trace highlight remained after stop`,
      );
      sceneSummaries.push({
        key: expected.key,
        nodes: state.nodes,
        edges: state.edges,
        scrollHeight: state.scrollHeight,
      });
    }

    await page.locator('.tab[data-tab="overview"]').click();
    await page.waitForTimeout(100);
    await page.evaluate(() => window.scrollTo(0, 0));

    const baseline = await page.evaluate(() => ({
      zoom: document.querySelector("#zoomReadout").textContent,
      transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
    }));
    const scrollInput = await performPageScroll(page, browserName, viewport);
    const afterNativeScroll = await page.evaluate(() => ({
      y: window.scrollY,
      zoom: document.querySelector("#zoomReadout").textContent,
      transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
    }));
    assert(
      afterNativeScroll.y > 20,
      `${label}: ${scrollInput} did not scroll page (scrollY=${afterNativeScroll.y})`,
    );
    assert(
      afterNativeScroll.zoom === baseline.zoom,
      `${label}: scrolling changed zoom ${baseline.zoom} -> ${afterNativeScroll.zoom}`,
    );
    assert(
      afterNativeScroll.transform === baseline.transform,
      `${label}: scrolling changed camera transform`,
    );

    await page.evaluate(() => window.scrollTo(0, 0));
    await page.locator("#zoomIn").click();
    await page.waitForTimeout(100);
    const zoomed = await page.evaluate(() => ({
      zoom: document.querySelector("#zoomReadout").textContent,
      transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
    }));
    assert(zoomed.zoom === "120%", `${label}: manual zoom did not reach 120% (${zoomed.zoom})`);
    const scrollInputWhileZoomed = await performPageScroll(page, browserName, viewport);
    const afterZoomedScroll = await page.evaluate(() => ({
      y: window.scrollY,
      zoom: document.querySelector("#zoomReadout").textContent,
      transform: document.querySelector("#ctCamera")?.getAttribute("transform") || "",
    }));
    assert(
      afterZoomedScroll.y > 20,
      `${label}: ${scrollInputWhileZoomed} did not scroll while zoomed`,
    );
    assert(
      afterZoomedScroll.zoom === "120%" && afterZoomedScroll.transform === zoomed.transform,
      `${label}: scroll changed explicitly selected zoom`,
    );
    await page.locator("#fitView").click();
    await page.waitForTimeout(100);
    assert(
      (await page.locator("#zoomReadout").textContent()) === "100%",
      `${label}: fit button did not reset zoom`,
    );

    await page.evaluate(() => window.scrollTo(0, 0));
    const firstNode = page.locator("#diagramSvg .ct-node").first();
    assert((await firstNode.count()) === 1, `${label}: first node missing`);
    const firstNodeId = await firstNode.getAttribute("data-node");
    const surface = firstNode.locator(".ct-surface").first();
    const hoverBefore = await surface.evaluate((element) => {
      const style = getComputedStyle(element);
      return `${style.stroke}|${style.strokeWidth}`;
    });
    await firstNode.hover();
    await page.waitForTimeout(160);
    const hoverAfter = await surface.evaluate((element) => {
      const style = getComputedStyle(element);
      return `${style.stroke}|${style.strokeWidth}`;
    });
    assert(hoverBefore !== hoverAfter, `${label}: SVG node hover style did not change`);

    await firstNode.click();
    await page.waitForTimeout(320);
    const inspector = await page.evaluate(() => {
      const panel = document.querySelector("#inspector");
      const rect = panel.getBoundingClientRect();
      return {
        open: panel.classList.contains("is-open"),
        title: document.querySelector("#inspectorTitle").textContent,
        body: document.querySelector("#inspectorBody").innerText,
        chips: document.querySelectorAll(".rel-chip").length,
        panelLeft: rect.left,
        panelRight: rect.right,
        viewportWidth: window.innerWidth,
      };
    });
    assert(inspector.open, `${label}: node click did not open inspector`);
    assert(inspector.title.length > 0, `${label}: inspector title empty`);
    assert(inspector.body.includes("职责范围"), `${label}: responsibility missing`);
    assert(inspector.body.includes("故障与护栏"), `${label}: guardrail missing`);
    assert(inspector.chips > 0, `${label}: relation chips missing`);
    assert(
      inspector.panelLeft >= -1 && inspector.panelRight <= inspector.viewportWidth + 1,
      `${label}: inspector escaped viewport`,
    );
    await page.screenshot({
      path: path.join(outDir, `${browserName}-${viewport.name}-inspector.png`),
      fullPage: false,
    });

    const previousTitle = inspector.title;
    await page.locator(".rel-chip").first().click();
    await page.waitForTimeout(250);
    const relatedTitle = (await page.locator("#inspectorTitle").textContent()) || "";
    assert(relatedTitle.length > 0, `${label}: relation jump emptied inspector`);
    assert(relatedTitle !== previousTitle, `${label}: relation jump did not change node`);
    await page.keyboard.press("Escape");
    await page.waitForTimeout(320);
    assert(
      !(await page.locator("#inspector").evaluate((element) =>
        element.classList.contains("is-open"),
      )),
      `${label}: Escape did not close inspector`,
    );

    await page.locator("#fitView").click();
    await page.waitForTimeout(100);
    await page.evaluate(() => window.scrollTo(0, 0));
    const keyboardNode = page.locator(`#diagramSvg .ct-node[data-node="${firstNodeId}"]`);
    await keyboardNode.focus();
    await page.keyboard.press("Enter");
    await page.waitForTimeout(180);
    assert(
      await page.locator("#inspector").evaluate((element) =>
        element.classList.contains("is-open"),
      ),
      `${label}: keyboard Enter did not open inspector`,
    );
    await page.keyboard.press("Escape");
    await page.waitForTimeout(320);

    await page.locator('.tab[data-tab="overview"]').click();
    await page.waitForTimeout(100);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.locator("#traceToggle").click();
    await page.waitForTimeout(1750);
    const traceAdvance = await page.evaluate(() => ({
      status: document.querySelector("#traceStatus").textContent,
      activeNodes: document.querySelectorAll("#diagramSvg .ct-node.is-trace").length,
      activeEdges: document.querySelectorAll("#diagramSvg .ct-edge.is-trace").length,
      y: window.scrollY,
    }));
    assert(
      traceAdvance.status.startsWith("02 /"),
      `${label}: trace did not advance to 02 (${traceAdvance.status})`,
    );
    assert(traceAdvance.activeNodes === 1, `${label}: wrong active trace node count`);
    assert(traceAdvance.activeEdges > 0, `${label}: trace edges missing after advance`);
    assert(traceAdvance.y === 0, `${label}: trace unexpectedly auto-scrolled page`);
    await page.locator("#traceStop").click();

    const svgDownloadPromise = page.waitForEvent("download");
    await page.locator("#exportSvg").click();
    const svgDownload = await svgDownloadPromise;
    const svgPath = path.join(outDir, `${browserName}-${viewport.name}-export.svg`);
    await svgDownload.saveAs(svgPath);
    const svgText = fs.readFileSync(svgPath, "utf8");
    assert(svgText.startsWith("<?xml"), `${label}: SVG export is not XML`);
    assert(svgText.includes('viewBox="0 0 1320 740"'), `${label}: SVG viewBox missing`);
    assert(svgText.includes("data-node="), `${label}: exported SVG has no nodes`);
    assert(!svgText.includes("<script"), `${label}: exported SVG contains script`);

    assert(errors.length === 0, `${label}: browser errors: ${errors.join(" | ")}`);
    assert(
      externalRequests.length === 0,
      `${label}: external requests: ${externalRequests.join(", ")}`,
    );

    results.push({
      viewport: viewport.name,
      initial: {
        title: initial.heading,
        scrollHeight: initial.scrollHeight,
        viewportHeight: initial.clientHeight,
        nodes: initial.nodes,
        edges: initial.edges,
        svgWidth: initial.svgWidth,
        svgHeight: initial.svgHeight,
      },
      mobileHorizontalScroll,
      scenes: sceneSummaries,
      scrollInput,
      scrollYAfterInput: afterNativeScroll.y,
      scrollDidNotChangeCamera: {
        at100: {
          before: baseline,
          after: afterNativeScroll,
        },
        at120: {
          before: zoomed,
          after: afterZoomedScroll,
        },
      },
      hover: { changed: hoverBefore !== hoverAfter },
      inspector: { title: inspector.title, relatedTitle, chips: inspector.chips },
      traceAdvance,
      export: { svgBytes: Buffer.byteLength(svgText) },
      errors,
      externalRequests,
    });
    await context.close();
  }

  await browser.close();
  return results;
}

for (const name of fs.readdirSync(outDir)) {
  if (/^(chromium|webkit)-.*\.(png|svg)$/.test(name)) {
    fs.rmSync(path.join(outDir, name));
  }
}

const report = {
  target,
  mode: "panorama-page-scroll",
  wheelZoomDisabled: true,
  manualZoomControls: true,
  pageScrollOwnedByBrowser: true,
  chromium: await runBrowser(chromium, "chromium"),
  webkit: await runBrowser(webkit, "webkit"),
};

fs.writeFileSync(path.join(outDir, "qa-report.json"), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));

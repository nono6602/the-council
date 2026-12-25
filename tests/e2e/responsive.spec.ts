import fs from "node:fs/promises";
import path from "node:path";
import { expect, test } from "@playwright/test";
import {
  createDemoSession,
  expectNoHorizontalOverflow,
  expectRuntimeIsolatedFromHistory,
  saveSession,
} from "./helpers";

test("all eight routes stay inside 1440, 1280, 1024, and 390px viewports", async ({
  page,
  request,
}) => {
  test.setTimeout(240_000);
  const session = await createDemoSession(request, {
    demo_case_id: "career-decisions",
    title: `响应式截图记录 ${Date.now()}`,
  });
  await saveSession(request, session.id);
  const screenshotDirectory = path.resolve("artifacts/final");
  await fs.mkdir(screenshotDirectory, { recursive: true });
  await page.emulateMedia({ reducedMotion: "reduce" });

  const routes = [
    {
      name: "home",
      path: "/",
      ready: ".home-hero",
    },
    {
      name: "chamber",
      path: `/chamber/${session.id}`,
      ready: ".roundtable-board",
      runtime: true,
    },
    {
      name: "review",
      path: `/review/${session.id}`,
      ready: ".review-hero",
      runtime: true,
    },
    {
      name: "report",
      path: `/report/${session.id}`,
      ready: ".report-cover",
      runtime: true,
    },
    {
      name: "history",
      path: "/history",
      ready: ".history-shell",
    },
    {
      name: "preferences",
      path: "/preferences",
      ready: ".preferences-shell",
    },
    {
      name: "settings",
      path: "/settings",
      ready: ".settings-shell",
    },
    {
      name: "manual",
      path: "/manual",
      ready: ".manual-shell",
    },
  ];
  const sizes = [
    { width: 1440, height: 1000, tag: "1440" },
    { width: 1280, height: 900, tag: "1280" },
    { width: 1024, height: 900, tag: "1024" },
    { width: 390, height: 844, tag: "390" },
  ];

  for (const size of sizes) {
    await page.setViewportSize({ width: size.width, height: size.height });
    for (const route of routes) {
      await page.goto(route.path);
      await expect(page.locator(route.ready).first()).toBeVisible({ timeout: 20_000 });
      await page.waitForLoadState("networkidle");
      await page.waitForTimeout(120);
      if (route.runtime) {
        await expectRuntimeIsolatedFromHistory(page);
      }
      await expectNoHorizontalOverflow(page, `${route.name} at ${size.tag}px`);
      await page.screenshot({
        path: path.join(screenshotDirectory, `${route.name}-${size.tag}.png`),
        fullPage: false,
      });
    }
  }
});

test("mobile drawer traps focus, closes with Escape, restores focus, and hides History in runtime", async ({
  page,
  request,
}) => {
  const session = await createDemoSession(request, {
    demo_case_id: "ai-human-agency",
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`/chamber/${session.id}`);
  await expect(page.locator(".roundtable-board")).toBeVisible();
  await expectRuntimeIsolatedFromHistory(page);

  const openButton = page.getByRole("button", { name: "打开菜单" });
  await openButton.click();
  const drawer = page.locator("#council-mobile-drawer");
  await expect(drawer).toBeVisible();
  const closeButton = drawer.getByRole("button", { name: "关闭菜单" });
  await expect(closeButton).toBeFocused();
  await closeButton.press("Shift+Tab");
  await expect(drawer.getByRole("link", { name: "设置" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(closeButton).toBeFocused();
  await expect(drawer.locator('a[href="/history"]')).toHaveCount(0);

  await page.keyboard.press("Escape");
  await expect(drawer).not.toHaveClass(/is-open/);
  await expect(drawer).toHaveAttribute("aria-hidden", "true");
  await expect(openButton).toBeFocused();

  await page.goto("/");
  await openButton.click();
  await expect(drawer).toBeVisible();
  await expect(drawer.locator('a[href="/history"]')).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(drawer).not.toHaveClass(/is-open/);
  await expect(drawer).toHaveAttribute("aria-hidden", "true");
});

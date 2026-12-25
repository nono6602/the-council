import fs from "node:fs/promises";
import path from "node:path";
import { expect, test } from "@playwright/test";
import {
  expectNoHorizontalOverflow,
  expectRuntimeIsolatedFromHistory,
  waitForDemoComplete,
} from "./helpers";

test("WebKit / Safari engine supports the core council flow", async ({ page }) => {
  await fs.mkdir(path.resolve("artifacts/final"), { recursive: true });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("让思考");
  await page.getByRole("button", { name: "载入案例：AI 与人的自主性" }).click();
  await page
    .locator("button")
    .filter({ hasText: "开启演示议会" })
    .last()
    .click();
  await expect(page).toHaveURL(/\/chamber\/ses_/);
  await expectRuntimeIsolatedFromHistory(page);
  await waitForDemoComplete(page, 30_000);
  await expect(page.locator(".roundtable-node")).toHaveCount(8);
  await expect(page.locator(".provenance-banner")).toContainText("DEMO");

  await page.getByRole("link", { name: "阅读综合报告" }).click();
  await expect(page.getByRole("heading", { name: /一个更清醒的答案/ })).toBeVisible();
  await expect(page.locator(".evidence-ledger__group")).toHaveCount(4);
  await expectRuntimeIsolatedFromHistory(page);
  await page.screenshot({
    path: "artifacts/final/safari-report-1440.png",
    fullPage: false,
  });

  await expectNoHorizontalOverflow(page, "Safari report");
});


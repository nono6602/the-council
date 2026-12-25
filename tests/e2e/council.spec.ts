import fs from "node:fs/promises";
import { expect, test } from "@playwright/test";
import {
  createDemoSession,
  expectNoHorizontalOverflow,
  expectRuntimeIsolatedFromHistory,
  resetPreferences,
  saveSession,
  setPreferences,
  waitForDemoComplete,
} from "./helpers";

function collectRuntimeErrors(page: import("@playwright/test").Page): string[] {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(`pageerror: ${error.message}`));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(`console: ${message.text()}`);
  });
  return errors;
}

async function expectContiguousReportToc(page: import("@playwright/test").Page) {
  const numbers = await page.locator(".report-toc ol li a > span").allTextContents();
  expect(numbers.length).toBeGreaterThanOrEqual(12);
  expect(numbers).toEqual(numbers.map((_, index) => String(index + 1).padStart(2, "0")));
  expect(new Set(numbers).size).toBe(numbers.length);
}

test.describe("THE COUNCIL core workflows", () => {
  test("home validates input, blocks duplicate submit, and completes a demo report with export", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    const runtimeErrors = collectRuntimeErrors(page);
    await resetPreferences(request);

    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("让思考");
    await expect(page.locator(".case-row")).toHaveCount(3);
    await expect(page.getByText("演示模式 · 模拟内容")).toBeVisible();
    const contextSwitch = page.getByRole("switch", {
      name: "附加已保存背景到本次运行",
    });
    await expect(contextSwitch).toHaveAttribute("aria-checked", "false");

    const launchButton = page
      .locator("button")
      .filter({ hasText: "开启演示议会" })
      .last();
    await launchButton.click();
    await expect(page.getByRole("alert").first()).toContainText("先写下你正在思考的问题");

    const questionInput = page.locator("#inquiry-question");
    await questionInput.fill("问".repeat(4001));
    await launchButton.click();
    await expect(page.getByRole("alert").first()).toContainText("问题不能超过 4000 个字符");

    const longQuestion = `长文本边界：${"在不确定条件下比较长期稳定与探索空间，并说明如何验证假设。".repeat(105)}`;
    expect(longQuestion.length).toBeGreaterThan(2000);
    expect(longQuestion.length).toBeLessThanOrEqual(4000);
    await questionInput.fill(longQuestion);
    await expect(page.locator(".char-count")).toContainText(
      longQuestion.length.toLocaleString("en-US"),
    );
    await expect(page.locator(".composer-error")).toHaveCount(0);
    await questionInput.fill("");

    await page.getByRole("button", { name: "载入案例：毕业后的职业选择" }).click();
    await expect(questionInput).toHaveValue(/稳定/);
    await expect(page.getByRole("radio", { name: /先客观，后排序/ })).toHaveAttribute(
      "aria-checked",
      "true",
    );

    const sessionRequests: Array<{ postDataJSON: () => Record<string, unknown> }> = [];
    const onRequest = (incoming: import("@playwright/test").Request) => {
      if (
        incoming.method() === "POST" &&
        new URL(incoming.url()).pathname === "/api/sessions"
      ) {
        sessionRequests.push(incoming);
      }
    };
    page.on("request", onRequest);
    await launchButton.evaluate((element) => {
      const button = element as HTMLButtonElement;
      button.click();
      button.click();
    });
    await expect(page).toHaveURL(/\/chamber\/ses_/);
    await expect.poll(() => sessionRequests.length).toBe(1);
    page.off("request", onRequest);
    const payload = sessionRequests[0].postDataJSON();
    expect(payload.mode).toBe("demo");
    expect(payload.use_saved_context).toBe(false);
    expect(payload.personalization_mode).toBe("objective_first");

    await waitForDemoComplete(page);
    await expectRuntimeIsolatedFromHistory(page);
    await expect(page.locator(".roundtable-node")).toHaveCount(8);
    await expect(page.locator(".roundtable-relations path").first()).toBeVisible();
    await expect(page.locator(".provenance-banner")).toContainText("DEMO");

    const firstSeat = page.locator(".roundtable-node").first();
    await firstSeat.click();
    const drawer = page.locator(".expert-drawer");
    await expect(drawer).toBeVisible();
    await expect(page.locator(".drawer-section--finding")).toBeVisible();
    await expect(drawer.getByRole("button", { name: "关闭" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(drawer).toBeHidden();
    await expect(firstSeat).toBeFocused();

    await page.getByRole("link", { name: "进入交叉评审" }).click();
    await expect(page).toHaveURL(/\/review\/ses_/);
    await expectRuntimeIsolatedFromHistory(page);
    await expect(page.locator(".cross-review-card").first()).toBeVisible();

    await page.getByRole("button", { name: /What am I missing\?/ }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.getByRole("button", { name: "启动这一轮" }).click();
    await expect(page.getByText("遗漏探索已完成。", { exact: true })).toBeVisible({
      timeout: 20_000,
    });

    await page.getByRole("link", { name: "前往综合报告" }).click();
    await expect(page).toHaveURL(/\/report\/ses_/);
    await expectRuntimeIsolatedFromHistory(page);
    await expect(page.getByRole("heading", { name: /一个更清醒的答案/ })).toBeVisible();
    await expect(page.locator(".evidence-ledger__group")).toHaveCount(4);
    await expect(page.locator(".provenance-banner")).toContainText("DEMO");
    await expectContiguousReportToc(page);

    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "Markdown", exact: true }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/^the-council-.*\.md$/);
    const downloadPath = await download.path();
    expect(downloadPath).toBeTruthy();
    const markdown = await fs.readFile(downloadPath as string, "utf8");
    expect(markdown).toContain("# THE COUNCIL —");
    expect(markdown.length).toBeGreaterThan(500);

    await page.evaluate(() => {
      (window as unknown as { __printed?: boolean }).__printed = false;
      window.print = () => {
        (window as unknown as { __printed?: boolean }).__printed = true;
      };
    });
    await page.getByRole("button", { name: "打印 / PDF" }).click();
    await expect
      .poll(() =>
        page.evaluate(
          () => (window as unknown as { __printed?: boolean }).__printed === true,
        ),
      )
      .toBe(true);

    await expectNoHorizontalOverflow(page, "demo report");
    expect(runtimeErrors).toEqual([]);
  });

  test("all three demo cases complete the chamber → review → report workflow", async ({
    page,
    request,
  }) => {
    test.setTimeout(180_000);
    await resetPreferences(request);
    const cases = [
      {
        aria: "载入案例：毕业后的职业选择",
        question: /稳定/,
        verifyPersonalisation: true,
      },
      {
        aria: "载入案例：美妆 De-influencing 研究",
        question: /de-influencing/,
        verifyPersonalisation: false,
      },
      {
        aria: "载入案例：AI 与人的自主性",
        question: /越来越个性化的 AI/,
        verifyPersonalisation: false,
      },
    ];

    for (const item of cases) {
      await page.goto("/");
      await page.getByRole("button", { name: item.aria }).click();
      await expect(page.locator("#inquiry-question")).toHaveValue(item.question);
      await page.getByRole("radio", { name: /先客观，后排序/ }).click();
      for (let index = 0; index < 2; index += 1) {
        const decrease = page.getByRole("button", { name: "减少一轮" });
        if (await decrease.isEnabled()) await decrease.click();
      }
      await page
        .locator("button")
        .filter({ hasText: "开启演示议会" })
        .last()
        .click();
      await expect(page).toHaveURL(/\/chamber\/ses_/);
      await expectRuntimeIsolatedFromHistory(page);
      await waitForDemoComplete(page, 35_000);
      await expect(page.locator(".roundtable-node")).toHaveCount(8);
      await expect(page.locator(".roundtable-relations path").first()).toBeVisible();
      await expect(page.locator(".provenance-banner")).toContainText("DEMO");

      await page.getByRole("link", { name: "进入交叉评审" }).click();
      await expect(page).toHaveURL(/\/review\/ses_/);
      await expectRuntimeIsolatedFromHistory(page);
      await expect(page.locator(".cross-review-card").first()).toBeVisible();

      await page.getByRole("link", { name: "前往综合报告" }).click();
      await expect(page).toHaveURL(/\/report\/ses_/);
      await expectRuntimeIsolatedFromHistory(page);
      await expect(page.getByRole("heading", { name: /一个更清醒的答案/ })).toBeVisible();
      await expect(page.locator(".report-section")).toHaveCount(12, { timeout: 12_000 });
      await expect(page.locator(".evidence-ledger__group")).toHaveCount(4);
      await expect(page.locator(".provenance-banner")).toContainText("DEMO");
      await expectContiguousReportToc(page);
      if (item.verifyPersonalisation) {
        await expect(page.locator(".personalisation-verification")).toHaveClass(/is-verified/);
        await expect(page.getByText(/^Verified \d+\/\d+$/)).toBeVisible();
      }
      await expectNoHorizontalOverflow(page, `${item.aria} report`);
    }
  });

  test("Compare Models stays sealed until an explicit unblind debrief and tabs support keyboard navigation", async ({
    page,
    request,
  }) => {
    test.setTimeout(90_000);
    await resetPreferences(request);
    const session = await createDemoSession(request, {
      demo_case_id: "ai-human-agency",
      max_rounds: 1,
    });
    const rawResponse = await request.get(`/api/sessions/${session.id}`);
    const rawSession = await rawResponse.json();
    expect(rawSession.identity_map).toBeUndefined();

    let compareCalls = 0;
    const requestListener = (incoming: import("@playwright/test").Request) => {
      if (incoming.url().includes(`/api/sessions/${session.id}/compare-models`)) {
        compareCalls += 1;
      }
    };
    page.on("request", requestListener);

    await page.goto(`/report/${session.id}`);
    await expect(page.getByRole("link", { name: "打开 Compare Models 复盘" })).toBeVisible();
    await page.getByRole("link", { name: "打开 Compare Models 复盘" }).click();
    await expect(page).toHaveURL(new RegExp(`/review/${session.id}\\?tab=models`));

    await expect(page.locator(".compare-unblind-gate")).toBeVisible();
    await expect(page.locator(".model-card")).toHaveCount(0);
    expect(compareCalls).toBe(0);

    const crossTab = page.getByRole("tab", { name: /匿名交叉评审/ });
    await crossTab.focus();
    await crossTab.press("ArrowRight");
    const biasTab = page.getByRole("tab", { name: /偏见与盲点/ });
    await expect(biasTab).toHaveAttribute("aria-selected", "true");
    await expect(biasTab).toBeFocused();
    await biasTab.press("End");
    const modelsTab = page.getByRole("tab", { name: /模型比较/ });
    await expect(modelsTab).toHaveAttribute("aria-selected", "true");
    await expect(modelsTab).toBeFocused();
    expect(compareCalls).toBe(0);

    const compareResponse = page.waitForResponse(
      (response) =>
        response.url().includes(`/api/sessions/${session.id}/compare-models`) &&
        response.status() === 200,
    );
    await page.getByRole("button", { name: "显式解盲并比较模型" }).click();
    await compareResponse;
    await expect(page.locator(".compare-revealed-banner")).toContainText("已显式解盲");
    await expect(page.locator(".identity-map")).toBeVisible();
    await expect(page.locator(".model-card").first()).toBeVisible();
    await expect(page.locator(".model-card")).toHaveCount(rawSession.model_comparison.length);
    expect(compareCalls).toBe(1);
    page.off("request", requestListener);

    await page.reload();
    await expect(page.locator(".compare-unblind-gate")).toBeVisible();
    await expect(page.locator(".model-card")).toHaveCount(0);
  });

  test("six special actions run through the backend, with remove-bias creating an isolated Zero Context run", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    await resetPreferences(request);
    const session = await createDemoSession(request, {
      demo_case_id: "beauty-deinfluencing",
      max_rounds: 1,
    });
    const initialExperts = session.experts.length;
    await page.goto(`/chamber/${session.id}`);
    const inviteNavigation = page.waitForURL(
      new RegExp(`/review/${session.id}\\?action=ask_expert`),
    );
    await page.getByRole("link", { name: "邀请新专家" }).click();
    await inviteNavigation;
    await expect(page.getByRole("dialog")).toContainText("邀请另一位专家");
    await page.getByRole("button", { name: "取消" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(page.locator(".special-action")).toHaveCount(6);

    const runSimpleAction = async (
      buttonName: RegExp,
      toastText: string,
      prompt?: string,
    ) => {
      await page.getByRole("button", { name: buttonName }).click();
      await expect(page.getByRole("dialog")).toBeVisible();
      if (prompt) {
        await page.locator(".action-modal-copy textarea").fill(prompt);
      }
      await page.getByRole("button", { name: "启动这一轮" }).click();
      await expect(page.getByText(toastText, { exact: true })).toBeVisible({
        timeout: 25_000,
      });
      await expect(page.getByRole("dialog")).toBeHidden();
      await expect(page.locator(".special-action").first()).toBeEnabled();
    };

    await runSimpleAction(/What am I missing\?/, "遗漏探索已完成。", "关注低资源方案");
    await runSimpleAction(/挑战共识/, "反方质询已完成。", "挑战主流结论");

    await page.getByRole("button", { name: /邀请新专家/ }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await dialog.getByLabel("专家姓名 *").fill("Dr. Lin QA");
    await dialog.getByLabel("专业角色 *").fill("批判性设计研究者");
    await dialog.getByLabel("专长（逗号分隔）").fill("算法伦理，受众研究");
    await dialog.getByLabel("评估目标（逗号分隔）").fill("识别遗漏假设，提出验证方案");
    await dialog.getByRole("button", { name: "启动这一轮" }).click();
    await expect(page.getByText("新专家已加入并完成独立评估。", { exact: true })).toBeVisible({
      timeout: 25_000,
    });
    await expect(page.getByRole("dialog")).toBeHidden();

    await runSimpleAction(/追问专家/, "追问已记录。", "如果证据质量不足，应优先补充什么？");
    await runSimpleAction(/重开讨论/, "新信息已触发补充评估。", "新增信息：预算只有原来的三分之一。");

    const afterActionsResponse = await request.get(`/api/sessions/${session.id}`);
    const afterActions = await afterActionsResponse.json();
    expect(afterActions.experts.length).toBe(initialExperts + 1);
    expect(afterActions.special_rounds.length).toBeGreaterThanOrEqual(4);
    expect(afterActions.status).toBe("complete");

    await page.getByRole("button", { name: /移除我的背景/ }).click();
    await expect(page.getByRole("dialog")).toContainText("Zero Context");
    await page.getByRole("button", { name: "启动这一轮" }).click();
    await expect(page.getByText("已隔离个人背景并创建客观复评。", { exact: true })).toBeVisible({
      timeout: 25_000,
    });
    await expect(page).toHaveURL(/\/chamber\/ses_/);
    const createdId = page.url().split("/chamber/")[1].split(/[/?#]/)[0];
    expect(createdId).not.toBe(session.id);
    await waitForDemoComplete(page, 35_000);
    const createdResponse = await request.get(`/api/sessions/${createdId}`);
    const created = await createdResponse.json();
    expect(created.personalization_mode).toBe("zero_context");
    expect(created.use_saved_context).not.toBe(true);
    expect(created.base_session_id).toBe(session.id);
    await expect(page.locator(".session-header")).toContainText("零背景");
  });

  test("manual comparison runs heuristic scan, launches a manual session, and reveals model comparison only on request", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    await resetPreferences(request);
    await page.goto("/manual");
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      "把不同 AI 的答案",
    );
    await expect(
      page.getByRole("switch", { name: "附加已保存背景到本次运行" }),
    ).toHaveAttribute("aria-checked", "false");

    await page.locator("#manual-question").fill(
      "Should a communications graduate choose a stable public-sector role or an experimental creative studio?",
    );
    const contentAreas = page.locator('textarea[id^="content-"]');
    await contentAreas
      .nth(0)
      .fill(
        "A stable public-sector role can reduce financial uncertainty while preserving time for a bounded creative portfolio. The answer depends on contract terms, learning feedback, savings runway and whether relocation is possible. Interview people who hold both jobs and verify current hiring conditions.",
      );
    await contentAreas
      .nth(1)
      .fill(
        "Choose the creative studio because it is more exciting and creative teams always grow faster. You should take the risk immediately, because stability makes people complacent and young graduates can easily recover from any mistake.",
      );

    await page.getByRole("button", { name: "添加一份" }).click();
    await page.getByRole("button", { name: "添加一份" }).click();
    await expect(contentAreas).toHaveCount(4);
    await expect(
      page.getByRole("button", { name: "已达四份上限" }),
    ).toBeDisabled();
    await page.getByRole("button", { name: "移除回答 D" }).click();
    await page.getByRole("button", { name: "移除回答 C" }).click();
    await expect(contentAreas).toHaveCount(2);

    await page.getByRole("button", { name: "先做结构扫描" }).click();
    await expect(page.getByText("这是结构线索，不是事实核验")).toBeVisible();
    await expect(page.locator(".manual-structural-result")).toHaveCount(2);
    await expect(page.locator(".manual-structural-result").first()).toContainText("覆盖线索");

    const payloads: Array<Record<string, unknown>> = [];
    const requestListener = (incoming: import("@playwright/test").Request) => {
      if (
        incoming.method() === "POST" &&
        new URL(incoming.url()).pathname === "/api/sessions"
      ) {
        payloads.push(incoming.postDataJSON());
      }
    };
    page.on("request", requestListener);
    await page.getByRole("button", { name: "启动人工比较议会" }).click();
    await expect(page).toHaveURL(/\/chamber\/ses_/);
    await expect.poll(() => payloads.length).toBe(1);
    page.off("request", requestListener);
    expect(payloads[0].mode).toBe("manual");
    expect(payloads[0].use_saved_context).toBe(false);
    expect((payloads[0].manual_responses as unknown[]).length).toBe(2);

    await waitForDemoComplete(page, 35_000);
    await expectRuntimeIsolatedFromHistory(page);
    await page.getByRole("link", { name: "进入交叉评审" }).click();
    await expect(page).toHaveURL(/\/review\/ses_/);
    await page.getByRole("tab", { name: /模型比较/ }).click();
    await expect(page.locator(".compare-unblind-gate")).toBeVisible();
    await expect(page.locator(".model-card")).toHaveCount(0);
    const compareResponse = page.waitForResponse(
      (response) =>
        response.url().includes("/compare-models") && response.status() === 200,
    );
    await page.getByRole("button", { name: "显式解盲并比较模型" }).click();
    await compareResponse;
    await expect(page.locator(".model-card")).toHaveCount(2);
    await expect(page.locator(".human-rating")).toHaveCount(2);
    await expect(page.locator('.human-rating input[type="range"]').first()).toBeVisible();
    await page.locator(".human-rating__notes textarea").first().fill(
      "需要核实行业增长与个人财务缓冲。",
    );
    await page.getByRole("button", { name: "保存人工评审" }).first().click();
    await expect(page.getByText("人工评审已保存。", { exact: true })).toBeVisible();

    await page.getByRole("link", { name: "前往综合报告" }).click();
    await expect(page.getByRole("heading", { name: /一个更清醒的答案/ })).toBeVisible();
    await expectRuntimeIsolatedFromHistory(page);
  });

  test("History excludes unsaved runs, appears only after explicit save, survives refresh, and supports rename/delete/clear-all", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    await resetPreferences(request);
    const stamp = Date.now();
    const unsavedTitle = `显式保存校验 ${stamp}`;
    const savedTitle = `既有已保存记录 ${stamp}`;
    const renamedTitle = `${unsavedTitle} · 已重命名`;

    const first = await createDemoSession(request, {
      demo_case_id: "career-decisions",
      title: unsavedTitle,
    });
    const second = await createDemoSession(request, {
      demo_case_id: "ai-human-agency",
      title: savedTitle,
    });
    await saveSession(request, second.id);

    const beforeSave = await (await request.get("/api/sessions")).json();
    expect(beforeSave.items.some((item: { id: string }) => item.id === first.id)).toBe(false);
    const savedSecond = beforeSave.items.find((item: { id: string }) => item.id === second.id);
    expect(savedSecond?.is_saved).toBe(true);

    await page.goto("/history");
    const search = page.getByPlaceholder("搜索问题、标题或领域…");
    await search.fill(unsavedTitle);
    await expect(page.getByText(unsavedTitle, { exact: true })).toHaveCount(0);
    await page.getByRole("button", { name: "清除搜索" }).click();
    await expect(page.getByText(savedTitle, { exact: true })).toBeVisible();
    const demoFilter = page.getByRole("button", { name: /^Demo/ });
    await demoFilter.click();
    await expect(demoFilter).toHaveAttribute("aria-pressed", "true");
    await page.getByRole("button", { name: /^全部/ }).click();

    await page.goto(`/chamber/${first.id}`);
    await expectRuntimeIsolatedFromHistory(page);
    await expect(page.getByText("未保存草稿 · 仅本次运行", { exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByText("未保存草稿 · 仅本次运行", { exact: true })).toBeVisible();
    await expectRuntimeIsolatedFromHistory(page);

    await page.getByRole("button", { name: "保存本次运行" }).click();
    await expect(page.getByText("本次运行已显式保存到本地档案。", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "已保存" })).toBeDisabled();
    await page.reload();
    await expect(page.getByRole("button", { name: "已保存" })).toBeDisabled();

    for (const path of [`/review/${first.id}`, `/report/${first.id}`]) {
      await page.goto(path);
      await expectRuntimeIsolatedFromHistory(page);
    }

    const savedList = await (await request.get("/api/sessions")).json();
    const savedFirst = savedList.items.find((item: { id: string }) => item.id === first.id);
    expect(savedFirst?.is_saved).toBe(true);
    expect(savedFirst?.saved_at).toBeTruthy();

    await page.goto("/history");
    await page.getByPlaceholder("搜索问题、标题或领域…").fill(unsavedTitle);
    await expect(page.getByText(unsavedTitle, { exact: true })).toBeVisible();
    await page.getByRole("button", { name: `重命名：${unsavedTitle}` }).click();
    await page.getByRole("textbox", { name: "记录标题" }).fill(renamedTitle);
    await page.getByRole("button", { name: "保存标题" }).click();
    await expect(page.getByText(renamedTitle, { exact: true })).toBeVisible();
    await page.reload();
    await page.getByPlaceholder("搜索问题、标题或领域…").fill(renamedTitle);
    await expect(page.getByText(renamedTitle, { exact: true })).toBeVisible();

    await page.getByRole("button", { name: `删除：${renamedTitle}` }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await expect(dialog).toContainText("永久删除这次评估");
    await page.getByRole("button", { name: "确认删除" }).click();
    await expect(page.getByText(renamedTitle, { exact: true })).toHaveCount(0);
    await page.getByPlaceholder("搜索问题、标题或领域…").fill("");
    await expect(page.getByText(savedTitle, { exact: true })).toBeVisible();

    const clearAll = page.getByRole("button", { name: "清空全部历史" });
    await clearAll.click();
    await expect(page.getByRole("dialog")).toContainText("清空全部已保存记录");
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(clearAll).toBeFocused();
    await clearAll.click();
    await page.getByRole("button", { name: /清空 \d+ 份记录/ }).click();
    await expect(page.getByText("档案还是空的", { exact: true })).toBeVisible();

    const cleared = await (await request.get("/api/sessions")).json();
    expect(cleared.items.some((item: { id: string }) => item.id === first.id)).toBe(false);
    expect(cleared.items.some((item: { id: string }) => item.id === second.id)).toBe(false);
  });

  test("settings are truthful, live modes are gated, and theme/language persist locally", async ({
    page,
    request,
  }) => {
    test.setTimeout(90_000);
    const settings = await (await request.get("/api/settings")).json();
    const liveProviders = settings.providers.filter(
      (provider: { id: string }) => !["demo", "manual"].includes(provider.id),
    );
    const connectedLive = liveProviders.filter(
      (provider: { configured: boolean; status: string }) =>
        provider.configured && provider.status === "connected",
    );

    await page.goto("/settings");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("工具要克制");
    await expect(page.locator(".provider-card")).toHaveCount(4);
    await expect(page.locator('input[type="password"]')).toHaveCount(0);
    await expect(
      page.getByText(/连接测试可能向服务商发送一次轻量只读请求/).first(),
    ).toBeVisible();
    await expect(page.getByText(/不会自动探测网络/).first()).toBeVisible();
    const body = await page.locator("body").innerText();
    expect(body).not.toMatch(/sk-[A-Za-z0-9_-]{12,}/);
    const storage = await page.evaluate(() => ({ ...localStorage }));
    expect(
      Object.keys(storage).filter(
        (key) => !["council-locale", "council-theme"].includes(key),
      ),
    ).toEqual([]);

    for (const provider of liveProviders) {
      const card = page
        .locator(".provider-card")
        .filter({ has: page.getByRole("heading", { name: provider.name, exact: true }) });
      await expect(card).toBeVisible();
      if (!provider.configured) {
        await expect(card).toContainText("未配置");
        await expect(card.getByRole("button", { name: /测试连接/ })).toBeDisabled();
      } else if (provider.status !== "connected") {
        await expect(card).toContainText("尚未测试");
        await expect(card.getByRole("button", { name: /测试连接/ })).toBeEnabled();
      } else {
        await expect(card).toContainText("连接已验证");
      }
    }

    await page.goto("/");
    const singleMode = page.getByRole("radio", { name: /单模型/ });
    const multiMode = page.getByRole("radio", { name: /多模型/ });
    if (connectedLive.length === 0) {
      await expect(singleMode).toBeDisabled();
      await expect(multiMode).toBeDisabled();
      await expect(page.locator(".composer-connection-note")).toContainText(
        /尚未验证 Provider 连接|未配置真实 Provider/,
      );
      await expect(
        page.locator(".composer-connection-note").getByRole("link", { name: /前往设置|测试连接/ }),
      ).toBeVisible();
      await page.getByRole("radio", { name: /Demo/ }).click();
      await expect(page.getByRole("radio", { name: /Demo/ })).toBeEnabled();
      await page.getByRole("radio", { name: /人工比较/ }).click();
      await expect(page.getByRole("radio", { name: /人工比较/ })).toBeEnabled();
    } else {
      await expect(singleMode).toBeEnabled();
    }

    await page.goto("/settings");
    const themeButton = page.getByRole("button", { name: "切换深浅模式" });
    const beforeTheme = await page.locator("html").getAttribute("data-theme");
    await themeButton.click();
    const toggledTheme = beforeTheme === "dark" ? "light" : "dark";
    await expect(page.locator("html")).toHaveAttribute("data-theme", toggledTheme);
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", toggledTheme);
    await page.getByRole("button", { name: "切换深浅模式" }).click();

    await page.getByRole("button", { name: "切换为英文" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Quiet tools");
    await expect
      .poll(() => page.evaluate(() => localStorage.getItem("council-locale")))
      .toBe("en");
    await page.reload();
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Quiet tools");
    await page.getByRole("button", { name: "Switch to Chinese" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText("工具要克制");
  });

  test("network outage and missing records fail honestly without leaking History navigation into runtime", async ({
    page,
  }) => {
    await page.route("**/api/**", (route) => route.abort("failed"));
    await page.goto("/");
    await expect(page.getByText(/无法连接本地服务/).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "重新载入" })).toBeVisible();

    await page.unroute("**/api/**");
    await page.goto("/chamber/ses_does_not_exist");
    await expect(page.getByRole("heading", { name: "没有找到这次议会" })).toBeVisible();
    await expectRuntimeIsolatedFromHistory(page);
    await expect(page.getByRole("link", { name: "发起新议题" })).toBeVisible();
  });

  test("saved profile consent never auto-injects context; each Home/Manual run must opt in explicitly", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    await resetPreferences(request);
    await page.goto("/preferences");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("你的背景");

    await page.getByRole("radio", { name: /挑战我的观点/ }).click();
    const consentSwitch = page.getByRole("switch", {
      name: "允许保存并由单次运行手动选用个人资料",
    });
    await consentSwitch.click();
    await expect(consentSwitch).toHaveAttribute("aria-checked", "true");

    await page.getByRole("textbox", { name: "个人偏好 / Preferences" }).fill("长期稳定");
    await page.getByRole("textbox", { name: "个人偏好 / Preferences" }).press("Enter");
    await page.getByRole("textbox", { name: "个人背景 / Background" }).fill("传播学本科");
    await page.getByRole("textbox", { name: "个人背景 / Background" }).press("Enter");
    await page.getByRole("textbox", { name: "硬约束 / Hard constraints" }).fill("未来十二个月需要稳定收入");
    await page.getByRole("textbox", { name: "硬约束 / Hard constraints" }).press("Enter");
    await page.getByRole("textbox", { name: "评价优先级 / Priorities" }).fill("自主权 > 起薪");
    await page.getByRole("textbox", { name: "评价优先级 / Priorities" }).press("Enter");
    await page.locator("#current-stance").fill("我认为稳定比探索更重要。");
    await page.getByRole("button", { name: "保存控制设置" }).click();
    await expect(page.getByText("个性化控制已保存。", { exact: true })).toBeVisible();

    await page.reload();
    await expect(page.getByRole("radio", { name: /挑战我的观点/ })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await expect(
      page.getByRole("switch", { name: "允许保存并由单次运行手动选用个人资料" }),
    ).toHaveAttribute("aria-checked", "true");
    await expect(page.locator("#current-stance")).toHaveValue("我认为稳定比探索更重要。");

    await page.goto("/");
    await expect(page.getByRole("radio", { name: /挑战我的观点/ })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    const contextSwitch = page.getByRole("switch", {
      name: "附加已保存背景到本次运行",
    });
    await expect(contextSwitch).toHaveAttribute("aria-checked", "false");
    await expect(contextSwitch).toBeEnabled();
    await expect(page.getByText("已保存字段预览（当前不附加）")).toBeVisible();
    await expect(
      page.locator(".context-attach").getByText("长期稳定", { exact: true }),
    ).toBeVisible();

    await page.getByRole("radio", { name: /零背景/ }).click();
    await expect(contextSwitch).toBeDisabled();
    await expect(contextSwitch).toHaveAttribute("aria-checked", "false");
    await page.getByRole("radio", { name: /挑战我的观点/ }).click();
    await expect(contextSwitch).toBeEnabled();
    await contextSwitch.click();
    await expect(contextSwitch).toHaveAttribute("aria-checked", "true");
    await expect(page.getByText("将附加的确切字段")).toBeVisible();
    await expect(page.getByText(/当前立场会成为反方寻找反例的目标/)).toBeVisible();

    const sessionRequest = page.waitForRequest(
      (incoming) =>
        incoming.method() === "POST" &&
        new URL(incoming.url()).pathname === "/api/sessions",
    );
    await page.locator("#inquiry-question").fill(
      "Should I prioritise long-term stability over an exploratory creative role after graduation?",
    );
    await page
      .locator("button")
      .filter({ hasText: "开启演示议会" })
      .last()
      .click();
    const requestPayload = (await sessionRequest).postDataJSON() as Record<
      string,
      unknown
    >;
    expect(requestPayload.personalization_mode).toBe("challenge_me");
    expect(requestPayload.use_saved_context).toBe(true);
    await expect(page).toHaveURL(/\/chamber\/ses_/);
    await waitForDemoComplete(page, 35_000);

    await page.getByRole("link", { name: "阅读综合报告" }).click();
    await expect(page.getByText("已显式附加", { exact: true })).toBeVisible();
    await expect(page.getByText(/本次运行显式附加了你的立场与相关背景/)).toBeVisible();

    await page.goto("/");
    await expect(
      page.getByRole("switch", { name: "附加已保存背景到本次运行" }),
    ).toHaveAttribute("aria-checked", "false");
    await page.goto("/manual");
    await expect(
      page.getByRole("switch", { name: "附加已保存背景到本次运行" }),
    ).toHaveAttribute("aria-checked", "false");
    await resetPreferences(request);
  });

  test("Objective First Before/After UI verifies equal option sets, complete ranks, and matching hashes", async ({
    page,
    request,
  }) => {
    test.setTimeout(120_000);
    await resetPreferences(request);
    await setPreferences(request, {
      mode: "objective_first",
      preferences: ["长期稳定", "创造性自主"],
      priorities: ["财务韧性", "成长速度"],
      background: ["传播学本科毕业生"],
      consent_to_use: true,
    });
    const session = await createDemoSession(request, {
      demo_case_id: "career-decisions",
      personalization_mode: "objective_first",
      use_saved_context: true,
      max_rounds: 1,
    });
    const personalisation = session.report?.personalisation;
    expect(personalisation, "career demo should include personalisation comparison").toBeTruthy();
    expect(personalisation.baseline_option_ids).toEqual(expect.any(Array));
    expect(personalisation.after_option_ids).toEqual(expect.any(Array));
    expect(personalisation.set_equal).toBe(true);
    expect(personalisation.baseline_hash).toBeTruthy();
    expect(personalisation.baseline_hash).toBe(personalisation.after_hash);
    expect(personalisation.total).toBe(personalisation.options.length);
    expect(personalisation.verified_preserved_count).toBe(personalisation.total);
    expect(new Set(personalisation.baseline_option_ids).size).toBe(
      personalisation.baseline_option_ids.length,
    );
    expect(new Set(personalisation.after_option_ids).size).toBe(
      personalisation.after_option_ids.length,
    );

    await page.goto(`/report/${session.id}`);
    await expect(page.getByRole("heading", { name: /一个更清醒的答案/ })).toBeVisible();
    const verification = page.locator(".personalisation-verification");
    await expect(verification).toBeVisible();
    await expect(verification).toHaveClass(/is-verified/);
    await expect(verification).toContainText(
      `Verified ${personalisation.total}/${personalisation.total}`,
    );
    await expect(page.locator(".personalisation-verification__issues")).toHaveCount(0);
    await expect(page.locator(".personalisation-verification__diff")).toHaveCount(0);
    await expect(page.getByText("已显式附加", { exact: true })).toBeVisible();

    const beforeLabels = await page
      .locator(".before-after__columns .rank-column:not(.rank-column--after) li > div > strong")
      .allTextContents();
    const afterLabels = await page
      .locator(".before-after__columns .rank-column--after li > div > strong")
      .allTextContents();
    expect(beforeLabels.length).toBe(personalisation.total);
    expect(afterLabels.length).toBe(personalisation.total);
    expect([...afterLabels].sort()).toEqual([...beforeLabels].sort());
    await resetPreferences(request);
  });
});

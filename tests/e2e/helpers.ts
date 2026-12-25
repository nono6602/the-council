import { expect, type APIRequestContext, type Page } from "@playwright/test";

export const DEFAULT_PREFERENCES = {
  mode: "objective_first",
  preferences: [],
  background: [],
  hard_constraints: [],
  priorities: [],
  current_stance: "",
  consent_to_use: false,
};

export async function resetPreferences(request: APIRequestContext) {
  const response = await request.put("/api/preferences", {
    data: DEFAULT_PREFERENCES,
  });
  expect(response.ok(), `reset preferences: ${response.status()}`).toBeTruthy();
}

export async function setPreferences(
  request: APIRequestContext,
  data: Partial<typeof DEFAULT_PREFERENCES>,
) {
  const response = await request.put("/api/preferences", {
    data: { ...DEFAULT_PREFERENCES, ...data },
  });
  expect(response.ok(), `set preferences: ${response.status()}`).toBeTruthy();
  return response.json();
}

export async function createDemoSession(
  request: APIRequestContext,
  options: {
    question?: string;
    demo_case_id?: string;
    personalization_mode?: string;
    use_saved_context?: boolean;
    max_rounds?: number;
    title?: string;
    locale?: "zh" | "en";
  } = {},
) {
  const response = await request.post("/api/sessions", {
    data: {
      question:
        options.question ??
        "Does increasingly personalised AI improve or restrict independent human decision-making?",
      mode: "demo",
      personalization_mode: options.personalization_mode ?? "objective_first",
      use_saved_context: options.use_saved_context ?? false,
      max_rounds: options.max_rounds ?? 0,
      locale: options.locale ?? "zh",
      demo_case_id: options.demo_case_id ?? "ai-human-agency",
      title: options.title,
    },
  });
  expect(response.status(), "create demo session").toBe(201);
  const created = await response.json();
  return waitForTerminal(request, created.id as string);
}

export async function waitForTerminal(
  request: APIRequestContext,
  sessionId: string,
  timeoutMs = 30_000,
) {
  const deadline = Date.now() + timeoutMs;
  let lastStatus = "unknown";
  while (Date.now() < deadline) {
    const poll = await request.get(`/api/sessions/${sessionId}`);
    expect(poll.ok(), `poll session ${sessionId}`).toBeTruthy();
    const session = await poll.json();
    lastStatus = session.status;
    if (["complete", "partial", "failed"].includes(session.status)) {
      expect(session.status, `demo session ${sessionId} should not fail`).not.toBe("failed");
      return session;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`Session ${sessionId} did not terminate (last status: ${lastStatus})`);
}

export async function saveSession(request: APIRequestContext, sessionId: string) {
  const response = await request.post(`/api/sessions/${sessionId}/save`);
  expect(response.ok(), `save session ${sessionId}`).toBeTruthy();
  return response.json();
}

export async function waitForDemoComplete(page: Page, timeout = 30_000) {
  await expect(page.locator(".roundtable-board h2")).toContainText(/评估完成|部分完成/, {
    timeout,
  });
}

export async function expectNoHorizontalOverflow(page: Page, label: string) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow, `${label} horizontal overflow`).toBeLessThanOrEqual(1);
}

export async function expectRuntimeIsolatedFromHistory(page: Page) {
  await expect(page.locator('.desktop-nav a[href="/history"]')).toHaveCount(0);
  await expect(page.locator('.mobile-nav a[href="/history"]')).toHaveCount(0);
  await expect(page.getByText("返回档案", { exact: true })).toHaveCount(0);
}

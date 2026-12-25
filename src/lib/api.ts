import type {
  CompareModelsResponse,
  CreateSessionPayload,
  DemoCase,
  ManualComparisonResponse,
  PersonalizationProfile,
  ProviderTestResponse,
  Session,
  SessionSummary,
  SettingsResponse,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError("无法连接本地服务。请确认后端已经启动。", 0);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as {
        detail?: string | Array<{ msg?: string }>;
        message?: string;
      };
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body.detail)) {
        message = body.detail.map((item) => item.msg).filter(Boolean).join(" · ") || message;
      } else if (body.message) {
        message = body.message;
      }
    } catch {
      const text = await response.text().catch(() => "");
      if (text) message = text.slice(0, 280);
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  getSettings: () => request<SettingsResponse>("/settings"),
  testProvider: (payload: { provider: string; model?: string }) =>
    request<ProviderTestResponse>("/providers/test", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getPreferences: () => request<PersonalizationProfile>("/preferences"),
  updatePreferences: (profile: Omit<PersonalizationProfile, "updated_at">) =>
    request<PersonalizationProfile>("/preferences", {
      method: "PUT",
      body: JSON.stringify(profile),
    }),
  getDemoCases: () => request<DemoCase[]>("/demo-cases"),
  createSession: (payload: CreateSessionPayload) =>
    request<Session>("/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getSessions: () => request<{ items: SessionSummary[] }>("/sessions"),
  getSession: (id: string) => request<Session>(`/sessions/${encodeURIComponent(id)}`),
  saveSession: async (id: string, current: Session): Promise<Session> => {
    const result = await request<
      | Session
      | { session?: Session; is_saved?: boolean; saved_at?: string | null }
    >(`/sessions/${encodeURIComponent(id)}/save`, { method: "POST" });
    if (!result) {
      return { ...current, is_saved: true, saved_at: new Date().toISOString() };
    }
    if ("experts" in result) return result;
    if (result.session) return result.session;
    return {
      ...current,
      is_saved: result.is_saved ?? true,
      saved_at: result.saved_at ?? new Date().toISOString(),
    };
  },
  getCompareModels: (id: string) =>
    request<CompareModelsResponse>(`/sessions/${encodeURIComponent(id)}/compare-models`),
  updateSession: (
    id: string,
    payload: {
      title?: string;
      experts?: unknown[];
      delete_expert_ids?: string[];
    },
  ) =>
    request<Session>(`/sessions/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteSession: (id: string) =>
    request<void>(`/sessions/${encodeURIComponent(id)}`, { method: "DELETE" }),
  clearSessions: () =>
    request<void>("/sessions", { method: "DELETE" }),
  runAction: (
    id: string,
    payload: {
      action: string;
      expert?: Record<string, unknown>;
      prompt?: string;
      target_expert_id?: string;
      locale?: string;
      model_id?: string;
      rating?: Record<string, unknown>;
    },
  ) =>
    request<{ session: Session; created_session_id?: string }>(
      `/sessions/${encodeURIComponent(id)}/actions`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    ),
  compareManual: (payload: {
    responses: Array<{ label: string; platform: string; content: string }>;
    criteria: string[];
    locale: "zh" | "en";
  }) =>
    request<ManualComparisonResponse>("/manual/compare", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  exportReport: async (id: string): Promise<string> => {
    const response = await fetch(
      `${API_BASE}/sessions/${encodeURIComponent(id)}/export?format=md`,
    );
    if (!response.ok) {
      throw new ApiError("报告导出失败，请稍后重试。", response.status);
    }
    return response.text();
  },
};

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  return "发生未知错误，请重试。";
}


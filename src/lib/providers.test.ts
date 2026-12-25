import { describe, expect, it } from "vitest";
import type { SettingsResponse } from "../types";
import {
  connectedModelEndpoints,
  connectedRealProviders,
  configuredRealProviders,
  isProviderConnected,
} from "./providers";

function settingsWith(
  openai: Partial<SettingsResponse["providers"][number]>,
  deepseek: Partial<SettingsResponse["providers"][number]> = {},
): SettingsResponse {
  return {
    providers: [
      {
        id: "openai",
        name: "OpenAI",
        configured: true,
        status: "untested",
        models: [
          {
            id: "model-a",
            name: "Model A",
            context_label: "128k",
            pricing_available: false,
          },
          {
            id: "model-b",
            name: "Model B",
            context_label: "128k",
            pricing_available: false,
          },
        ],
        note: "",
        supports_temperature: true,
        supports_json_mode: true,
        ...openai,
      },
      {
        id: "deepseek",
        name: "DeepSeek",
        configured: false,
        status: "unconfigured",
        models: [],
        note: "",
        supports_temperature: true,
        supports_json_mode: true,
        ...deepseek,
      },
      {
        id: "demo",
        name: "Demo",
        configured: true,
        status: "available_locally",
        models: [],
        note: "",
        supports_temperature: false,
        supports_json_mode: false,
      },
    ],
    defaults: { max_rounds: 2, max_tokens: 2000, temperature: 0.3, timeout_seconds: 45 },
    demo_notice: "",
  };
}

describe("provider connection gates", () => {
  it("keeps configured but untested providers out of live runs", () => {
    const settings = settingsWith({});
    expect(configuredRealProviders(settings)).toHaveLength(1);
    expect(connectedRealProviders(settings)).toEqual([]);
    expect(isProviderConnected(settings.providers[0])).toBe(false);
  });

  it("enables multi-model mode with two connected models on one provider", () => {
    const settings = settingsWith({ status: "connected" });
    expect(connectedRealProviders(settings)).toHaveLength(1);
    expect(connectedModelEndpoints(settings)).toHaveLength(2);
  });

  it("excludes failed provider tests", () => {
    const settings = settingsWith({ status: "failed", last_test: { status: "failed" } });
    expect(connectedRealProviders(settings)).toEqual([]);
  });

  it("keeps local Demo and manual engines available without network tests", () => {
    const settings = settingsWith({ status: "unconfigured", configured: false });
    expect(settings.providers[2].status).toBe("available_locally");
    expect(isProviderConnected(settings.providers[2])).toBe(true);
  });
});

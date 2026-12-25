import { describe, expect, it } from "vitest";
import { formatDuration, initials } from "./format";
import { relationLabel, stageIndex } from "./presentation";

describe("presentation helpers", () => {
  it("formats short and multi-minute durations", () => {
    expect(formatDuration(420)).toBe("420 ms");
    expect(formatDuration(1500)).toBe("1.5s");
    expect(formatDuration(65000)).toBe("1m 5s");
    expect(formatDuration(undefined)).toBe("—");
  });

  it("derives stable initials for human-readable expert labels", () => {
    expect(initials("Mira Chen")).toBe("MC");
    expect(initials("Auditor")).toBe("AU");
    expect(initials("  ")).toBe("?");
  });

  it("maps workflow stages to their ordinal positions", () => {
    expect(stageIndex("queued")).toBe(-1);
    expect(stageIndex("interpretation")).toBe(0);
    expect(stageIndex("synthesis")).toBe(6);
    expect(stageIndex("complete")).toBe(7);
  });

  it("localizes relation labels without inventing unknown types", () => {
    expect(relationLabel("challenge", "zh")).toBe("挑战");
    expect(relationLabel("support", "en")).toBe("Support");
    expect(relationLabel("custom_relation", "en")).toBe("custom_relation");
  });
});

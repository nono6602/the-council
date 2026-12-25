import { describe, expect, it } from "vitest";
import type { PersonalisationComparison } from "../types";
import { verifyPersonalisation } from "./personalisation";

function makeComparison(
  overrides: Partial<PersonalisationComparison> = {},
): PersonalisationComparison {
  return {
    mode: "objective_first",
    before_label: "Blind baseline",
    after_label: "Preference informed",
    options: [
      {
        id: "option-a",
        label: "Option A",
        rank_before: 1,
        rank_after: 2,
        summary: "A",
        preference_fit: [],
        tradeoffs: [],
        expert_support: [],
      },
      {
        id: "option-b",
        label: "Option B",
        rank_before: 2,
        rank_after: 1,
        summary: "B",
        preference_fit: [],
        tradeoffs: [],
        expert_support: [],
      },
    ],
    changes: [],
    preserved: ["Option A", "Option B"],
    disclosure: "Ranking changed; set preserved.",
    baseline_option_ids: ["option-a", "option-b"],
    after_option_ids: ["option-b", "option-a"],
    set_equal: true,
    restored_option_ids: [],
    baseline_hash: "hash-123",
    after_hash: "hash-123",
    verified_preserved_count: 2,
    total: 2,
    ...overrides,
  };
}

describe("verifyPersonalisation", () => {
  it("accepts a complete, equal, intact option set", () => {
    const result = verifyPersonalisation(makeComparison());
    expect(result.verified).toBe(true);
    expect(result.computedPreservedCount).toBe(2);
    expect(result.reasons).toEqual([]);
  });

  it("surfaces missing and extra options instead of trusting backend claims", () => {
    const result = verifyPersonalisation(
      makeComparison({
        baseline_option_ids: ["option-a", "option-b"],
        after_option_ids: ["option-b", "option-c"],
      }),
    );
    expect(result.verified).toBe(false);
    expect(result.missing).toEqual(["option-a"]);
    expect(result.extra).toEqual(["option-c"]);
    expect(result.reasons).toContain("set_mismatch");
  });

  it("rejects duplicate ids and incomplete rank sequences", () => {
    const result = verifyPersonalisation(
      makeComparison({
        after_option_ids: ["option-b", "option-b"],
        options: makeComparison().options.map((option, index) =>
          index === 0 ? { ...option, rank_after: 3 } : option,
        ),
      }),
    );
    expect(result.verified).toBe(false);
    expect(result.duplicateAfter).toContain("option-b");
    expect(result.invalidAfterRanks.length).toBeGreaterThan(0);
    expect(result.reasons).toContain("duplicate_after");
    expect(result.reasons).toContain("invalid_after_ranks");
  });

  it("requires independent verification metadata and matching hashes", () => {
    const missingMetadata = verifyPersonalisation(
      makeComparison({
        baseline_option_ids: undefined,
        after_option_ids: undefined,
        set_equal: undefined,
        verified_preserved_count: undefined,
        total: undefined,
      }),
    );
    expect(missingMetadata.verified).toBe(false);
    expect(missingMetadata.reasons).toContain("missing_independent_sets");

    const mismatchedHash = verifyPersonalisation(
      makeComparison({ after_hash: "hash-456" }),
    );
    expect(mismatchedHash.verified).toBe(false);
    expect(mismatchedHash.hashMismatch).toBe(true);
  });
});

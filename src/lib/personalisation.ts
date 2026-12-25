import type {
  ObjectiveCandidateSet,
  PersonalisationComparison,
  RankedOption,
} from "../types";

export interface PersonalisationVerification {
  verified: boolean;
  hasIndependentSets: boolean;
  computedSetEqual: boolean;
  baselineIds: string[];
  afterIds: string[];
  baselineCount: number;
  afterCount: number;
  missing: string[];
  extra: string[];
  duplicateBaseline: string[];
  duplicateAfter: string[];
  duplicateOptions: string[];
  invalidBeforeRanks: string[];
  invalidAfterRanks: string[];
  optionsMissingFromDetail: string[];
  detailMismatch: boolean;
  backendSetEqual: boolean | undefined;
  backendPreservedCount: number | undefined;
  total: number;
  computedPreservedCount: number;
  hashMismatch: boolean;
  restoredMismatch: string[];
  removedUnknownIds: string[];
  removedDuplicateIds: string[];
  objectiveSetMissing: string[];
  objectiveHashMismatch: boolean;
  reasons: string[];
}

function duplicatesIn(values: string[]): string[] {
  const counts = new Map<string, number>();
  for (const value of values) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts.entries()].filter(([, count]) => count > 1).map(([value]) => value);
}

function validPermutation(options: RankedOption[], rankKey: "rank_before" | "rank_after"): boolean {
  const ranks = options.map((option) => option[rankKey]);
  if (ranks.some((rank) => !Number.isInteger(rank) || rank < 1)) return false;
  const sorted = [...ranks].sort((a, b) => a - b);
  return sorted.every((rank, index) => rank === index + 1);
}

function invalidRankIds(
  ids: string[],
  optionMap: Map<string, RankedOption>,
  rankKey: "rank_before" | "rank_after",
  total: number,
  sequenceValid: boolean,
): string[] {
  const invalid = new Set<string>();
  if (!sequenceValid) {
    for (const option of optionMap.values()) {
      const rank = option[rankKey];
      if (!Number.isInteger(rank) || rank < 1 || rank > total) invalid.add(option.id);
    }
  }
  for (const id of ids) {
    const option = optionMap.get(id);
    const rank = option?.[rankKey];
    if (!option || !Number.isInteger(rank) || (rank ?? 0) < 1 || (rank ?? 0) > Math.max(total, 1)) {
      invalid.add(id);
    }
  }
  return [...invalid];
}

export function verifyPersonalisation(
  comparison: PersonalisationComparison,
  objectiveCandidateSet?: ObjectiveCandidateSet | null,
): PersonalisationVerification {
  const options = comparison.options ?? [];
  const optionMap = new Map(options.map((option) => [option.id, option]));
  const duplicateOptions = duplicatesIn(options.map((option) => option.id));
  const hasIndependentSets =
    Array.isArray(comparison.baseline_option_ids) &&
    Array.isArray(comparison.after_option_ids);
  const baselineIds = hasIndependentSets
    ? [...(comparison.baseline_option_ids ?? [])]
    : [...options].sort((a, b) => a.rank_before - b.rank_before).map((option) => option.id);
  const afterIds = hasIndependentSets
    ? [...(comparison.after_option_ids ?? [])]
    : [...options].sort((a, b) => a.rank_after - b.rank_after).map((option) => option.id);

  const duplicateBaseline = duplicatesIn(baselineIds);
  const duplicateAfter = duplicatesIn(afterIds);
  const baselineUnique = [...new Set(baselineIds)];
  const afterUnique = [...new Set(afterIds)];
  const afterSet = new Set(afterUnique);
  const baselineSet = new Set(baselineUnique);
  const missing = baselineUnique.filter((id) => !afterSet.has(id));
  const extra = afterUnique.filter((id) => !baselineSet.has(id));
  const computedSetEqual = missing.length === 0 && extra.length === 0;
  const total = options.length;

  const beforeSequenceValid = validPermutation(options, "rank_before");
  const afterSequenceValid = validPermutation(options, "rank_after");
  const invalidBeforeRanks = invalidRankIds(
    baselineUnique,
    optionMap,
    "rank_before",
    total,
    beforeSequenceValid,
  );
  const invalidAfterRanks = invalidRankIds(
    afterUnique,
    optionMap,
    "rank_after",
    total,
    afterSequenceValid,
  );

  const referencedIds = new Set([...baselineUnique, ...afterUnique]);
  const optionsMissingFromDetail = [...referencedIds].filter((id) => !optionMap.has(id));
  const optionIds = new Set(options.map((option) => option.id));
  const detailMismatch =
    optionIds.size !== options.length ||
    referencedIds.size !== options.length ||
    [...referencedIds].some((id) => !optionIds.has(id)) ||
    [...optionIds].some((id) => !referencedIds.has(id));

  const backendSetEqual = comparison.set_equal;
  const backendPreservedCount = comparison.verified_preserved_count;
  const computedPreservedCount = baselineUnique.filter((id) => afterSet.has(id)).length;
  const declaredTotal = comparison.total ?? total;
  const hashMismatch = Boolean(
    comparison.baseline_hash &&
      comparison.after_hash &&
      comparison.baseline_hash !== comparison.after_hash,
  );
  const restoredMismatch = (comparison.restored_option_ids ?? []).filter(
    (id) => !baselineSet.has(id) || !afterSet.has(id),
  );
  const removedUnknownIds = [...(comparison.removed_unknown_ids ?? [])];
  const removedDuplicateIds = [...(comparison.removed_duplicate_ids ?? [])];
  const objectiveBaselineIds = objectiveCandidateSet?.baseline_option_ids;
  const objectiveBaselineSet = new Set(objectiveBaselineIds ?? []);
  const objectiveSetMissing = Array.isArray(objectiveBaselineIds)
    ? [
        ...new Set([
          ...objectiveBaselineIds.filter((id) => !baselineSet.has(id)),
          ...baselineUnique.filter((id) => !objectiveBaselineSet.has(id)),
        ]),
      ]
    : [];
  const objectiveHashMismatch = Boolean(
    objectiveCandidateSet?.baseline_hash &&
      comparison.baseline_hash &&
      objectiveCandidateSet.baseline_hash !== comparison.baseline_hash,
  );

  const reasons: string[] = [];
  if (!hasIndependentSets) reasons.push("missing_independent_sets");
  if (!computedSetEqual) reasons.push("set_mismatch");
  if (duplicateBaseline.length) reasons.push("duplicate_baseline");
  if (duplicateAfter.length) reasons.push("duplicate_after");
  if (duplicateOptions.length) reasons.push("duplicate_options");
  if (invalidBeforeRanks.length || !beforeSequenceValid) reasons.push("invalid_before_ranks");
  if (invalidAfterRanks.length || !afterSequenceValid) reasons.push("invalid_after_ranks");
  if (optionsMissingFromDetail.length) reasons.push("missing_option_details");
  if (detailMismatch) reasons.push("detail_mismatch");
  if (backendSetEqual !== true || backendSetEqual !== computedSetEqual) {
    reasons.push("backend_set_claim_mismatch");
  }
  if (backendPreservedCount !== computedPreservedCount || declaredTotal !== total) {
    reasons.push("backend_count_mismatch");
  }
  if (hashMismatch) reasons.push("hash_mismatch");
  if (restoredMismatch.length) reasons.push("restored_mismatch");
  if (objectiveSetMissing.length) reasons.push("objective_candidate_set_mismatch");
  if (objectiveHashMismatch) reasons.push("objective_candidate_hash_mismatch");
  if (backendPreservedCount !== undefined && backendPreservedCount !== total) {
    if (!reasons.includes("backend_count_mismatch")) reasons.push("backend_count_mismatch");
  }

  const verified =
    hasIndependentSets &&
    computedSetEqual &&
    duplicateBaseline.length === 0 &&
    duplicateAfter.length === 0 &&
    duplicateOptions.length === 0 &&
    invalidBeforeRanks.length === 0 &&
    invalidAfterRanks.length === 0 &&
    beforeSequenceValid &&
    afterSequenceValid &&
    optionsMissingFromDetail.length === 0 &&
    !detailMismatch &&
    backendSetEqual === true &&
    backendPreservedCount === total &&
    declaredTotal === total &&
    !hashMismatch &&
    restoredMismatch.length === 0 &&
    objectiveSetMissing.length === 0 &&
    !objectiveHashMismatch;

  return {
    verified,
    hasIndependentSets,
    computedSetEqual,
    baselineIds,
    afterIds,
    baselineCount: baselineIds.length,
    afterCount: afterIds.length,
    missing,
    extra,
    duplicateBaseline,
    duplicateAfter,
    duplicateOptions,
    invalidBeforeRanks,
    invalidAfterRanks,
    optionsMissingFromDetail,
    detailMismatch,
    backendSetEqual,
    backendPreservedCount,
    total,
    computedPreservedCount,
    hashMismatch,
    restoredMismatch,
    removedUnknownIds,
    removedDuplicateIds,
    objectiveSetMissing,
    objectiveHashMismatch,
    reasons,
  };
}

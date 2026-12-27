# Recovering the May–June 2025 split

The July 1 list contains **102,019** names absent from the May 1 list and all earlier history. There are 47,726 scoped and 54,293 unscoped names. The missing June 1 list makes it impossible to measure the two monthly counts separately. In particular, packages deleted before July can be invisible.

## Dates and weights

1. Reconstruct that exact cohort from the pinned monthly lists and the pre-May 2022 creation archive. Verify all three counts.
2. Match full names to the eight package shards in [Open Index, open-npm](https://huggingface.co/datasets/open-index/open-npm/tree/6b38c006d1c54317fdf3baa0b968483525aa450a/data/packages) (ODC-By). Use the earliest valid `created_at` per matching name. This archive covers only part of npm. Its alphabetical coverage cannot be treated as a random sample.
3. In each scope group, rank all names by SHA-256 of the UTF-8 string `npm-2025-06-01:` followed by the name. Query the first 1,500 names per group for [npm registry metadata](https://github.com/npm/registry/blob/main/docs/responses/package-metadata.md). Preserve only the name digest, group and `time.created` in [the sample](sample.csv). Exclude archive matches from the sample calculation to avoid double counting.
4. For each group, let **R** be the group size minus the number with a usable archive date. Let **n** be the number of usable registry dates from the sample of the remainder. For each month, the weight equals the number of archive dates in that month plus **R / n** times the number of remaining sample dates in that month. Use [counts.csv](counts.csv) to reproduce the calculation.
5. Allocate the known group total in proportion to its two weights. Round May to the nearest integer and give June the remainder. Add the two groups for each monthly estimate. The quarterly calculation uses the observed interval directly.

Dates before May and on July 1 up to the closing time are included in the usable-date denominators but cast no vote for either calendar month. Dates before 2010 or after the July 1 cutoff are invalid. Missing dates include HTTP failures, size limits and unavailable records. All dates are UTC.

## Audit

The archive matched 25,609 of the 102,019 names. Among the 3,000 registry lookups, 810 overlapped the archive. All 799 overlapping lookups with usable dates agreed on the date bucket. This checks date consistency only. It cannot verify the missing snapshot.

After excluding overlaps, 2,091 additional names had usable dates. The resulting 27,700 unique dated names include 17,430 created in May or June. There were 9,964 earlier dates and 306 July dates. The calculation uses a ratio within each group and does not assume that 27,700 names are a representative sample of the entire registry.

## Interpretation

This estimates the **first-appearance split**, conditional on the measured interval. It assumes the two-month pattern of in-window creation dates also applies to delayed entries and names with no usable date within the window. A backlog cleared in one month would violate that assumption. The estimates cannot identify which missing names were actually listed by June 1. For analyses that require measured monthly values, use [the unfilled file](../../data/new_packages_observed.csv).

## Reproduce

Run from the repository root. To recalculate the published estimates from the committed evidence, run `python3 pipeline/reconstruct.py`. No network or extra libraries are required for that step.

For a full audit, first download the [standard inputs](../../README.md#rebuild). Use Python with DuckDB and curl. The second command below fetches the additional pinned archive shards (about 493 MB) and verifies their SHA-256 digests.

```sh
python3 pipeline/cohort.py .cache > .cache/cohort.txt
python3 pipeline/date_evidence.py .cache/cohort.txt .cache
python3 pipeline/reconstruct.py
python3 pipeline/test_build.py
```

To independently refresh the live registry sample, run `python3 pipeline/sample_dates.py .cache/cohort.txt .cache/fresh-sample.csv`. This makes 3,000 requests plus retries. Registry metadata and availability change. Compare the result with the pinned sample before replacing anything.

# npm release dataset

[Explore the interactive npm Release Atlas](https://harryluumn.github.io/npm-release-dataset/) · [Download monthly data](data/new_packages_monthly.csv)

**[Monthly new npm packages](data/new_packages_monthly.csv)** counts a package name once, including its scope. A new version of an existing name does not add another package. Names published and removed between monthly observations are excluded when the source reflects the removal. No download counts are used.

**December 27, 2026 edition** · 194 monthly values, including two estimates. November 2026 counted 125,399 new names. December has 110,586 as of 00:11 UTC on December 27 and remains provisional.

## May and June 2025 estimates

| Period | New names | Scoped | Unscoped | Basis |
| --- | ---: | ---: | ---: | --- |
| May 2025 | 49,190 | 23,732 | 25,458 | Estimated |
| June 2025 | 52,829 | 23,994 | 28,835 | Estimated |
| Both months | 102,019 | 47,726 | 54,293 | Observed interval |

[Quarterly totals](data/new_packages_quarterly.csv) cover every quarter from 2010 Q4 to 2026 Q4. The first and last are partial. Use this file when a continuous series is needed. The pipeline never allocates counts across quarters when an interval straddles a quarter boundary.

The [name list](https://registry.npmjs.org/all-the-package-names) jumped from version 2.0.2154 on May 14, 2025 to 2.0.2155 on July 1. The [June 1 upstream commit](https://github.com/nice-registry/all-the-package-repos/commit/a0a4a027aeee92d26671a71b9029f55115d885d2) changed only metadata and reported an error. The [last package file update before June ended](https://github.com/nice-registry/all-the-package-repos/commit/d1730262b5c5b90aadc053a4092d8c798b1890a7) was May 2.

The May 1 to July 1 interval recorded 102,019 first appearances. We estimated the split using the relative frequencies of May and June creation dates for these names, separately for scoped and unscoped packages. The [method and evidence](pipeline/evidence/README.md) combine Open Index metadata with a stratified sample of 3,000 npm registry lookups. Names can appear in a list long after creation, so the true monthly split remains unknown. Use the [unfilled CSV](data/new_packages_observed.csv) if your analysis excludes estimates.

The 2025 Q2 count is 20,125 for April plus 102,019 for May–June, or **122,144**. The July 1 list arrived at 18:28 UTC. The value measures first appearances between snapshots and can miss short-lived packages.

## Coverage

| Period (UTC) | Measurement | Caveat |
| --- | --- | --- |
| November 2010 – April 2022 | Creation month of names surviving in a July 2023 archive | Earlier removals are invisible. November 2010 starts on November 9. |
| May 2022 onward | First appearance in pinned package-name lists | A closing snapshot approximates month end. Returning names are excluded. |
| May and June 2025 | No June 1 list available | Both rows use `status=estimated`. The measured combined count is in the intervals file. |

**Treat May 2022 as a change of method.** Earlier data cannot reconstruct exactly which packages were present at each historical month end. Compare within a method when studying trends. The first surviving timestamp is [sprintf on November 9, 2010](https://registry.npmjs.org/sprintf). A Unix epoch placeholder for [tld](https://registry.npmjs.org/tld) is excluded. The dataset cannot establish when the first package ever appeared on npm.

## Files and method

- [Monthly CSV](data/new_packages_monthly.csv) includes the count, scoped and unscoped components, method and status. Scoped names start with `@`. Filter out `estimated` to omit the reconstructed split.
- [Creation history](data/creation_month.csv) retains the historical series through June 2023, including the overlap for comparison. It is derived from the [hyperparam/npm archive](https://huggingface.co/datasets/hyperparam/npm/tree/dabd5355dd27783d1e48cc36a60c53bf5e1f435c) using the earliest valid UTC creation timestamp per full name. Do not add the overlapping observations to the main series.
- [Snapshot intervals](data/intervals.csv) reconcile opening and closing counts. Closing equals opening plus new and returning names minus disappeared names. The boundary label YYYY-MM represents the first available snapshot of that month. See [exact UTC publication times and integrity hashes](pipeline/snapshots.csv).
- [jsDelivr's package lists](https://github.com/nice-registry/all-the-package-names) supply the second period. The May 2022 baseline and all earlier historical names initialize the set of known names. Each subsequent list contributes only previously unseen names. Once counted, a name stays in the history after removal.

For example, 35,522 names appeared in the June 2022 list relative to May. Of these, 3,425 already had a pre-May creation date. The May observation is **32,097**. Earlier snapshot-only estimates may differ because they did not check that earlier history.

A `partial_start` month lacks the beginning of the period. `survivors` denotes historical archive coverage. `observed` denotes a normal snapshot interval. `late_boundary` marks adjacent intervals affected by the March 2, 2023 or July 1, 2025 evening cutoff. `missing_boundary` means multiple months cannot be separated. `provisional` uses the latest in-month list and may include packages removed before month end. Exclude it from comparisons of closed months.

The [upstream script](https://github.com/nice-registry/all-the-package-names/blob/master/script/build.js) filters numeric-looking names. Registry cleanup, stale entries, automated publishing, spam and name reuse can affect counts. One repository can produce many packages. A drop in observed removals after the 2025 gap warrants caution when interpreting later counts.

## Rebuild

Use Python 3, curl and DuckDB for Python (tested with 1.4.3). Allow about 1.5 GB for compressed inputs and several GB of RAM. Only metadata is read. The builder checks the historical SHA-256 and npm SHA-512 integrity values.

```sh
python3 pipeline/fetch.py .cache
python3 pipeline/build.py .cache
python3 pipeline/test_build.py
git diff --exit-code -- data/
```

To refresh, run `python3 pipeline/update.py` before those steps and review the resulting diff. This reads the [npm release manifest](https://registry.npmjs.org/all-the-package-names), retains closed cutoffs and replaces the provisional snapshot. The committed CSVs can be used without downloading the source archives.

## Version counts

The main series measures new names. A list of names cannot identify every version release. [Optional BigQuery SQL](pipeline/version_activity.sql) calculates distinct name/version pairs, active package names and releases per active package using [deps.dev](https://docs.deps.dev/bigquery/v1/). It includes prereleases and uses the latest available upstream metadata. Its coverage and deletion rules differ from the main series. This query has not been run against BigQuery and no version totals are included.

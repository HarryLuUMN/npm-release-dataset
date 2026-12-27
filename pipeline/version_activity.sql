-- Optional BigQuery Standard SQL. This uses a different population from the name snapshots.
-- Include prereleases. A package name with several published versions counts once per month.
WITH versions AS (
  SELECT Name, Version, MIN(UpstreamPublishedAt) AS published_at
  FROM `bigquery-public-data.deps_dev_v1.PackageVersionsLatest`
  WHERE System = 'NPM' AND UpstreamPublishedAt > TIMESTAMP '1970-01-01 00:00:00+00'
  GROUP BY Name, Version
)
SELECT
  DATE_TRUNC(DATE(published_at), MONTH) AS month,
  COUNT(*) AS total_releases,
  COUNT(DISTINCT Name) AS active_packages,
  COUNT(*) / COUNT(DISTINCT Name) AS releases_per_active_package
FROM versions
GROUP BY 1
ORDER BY 1;

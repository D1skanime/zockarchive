# Phase 91: small synthetic database measurements

The disposable databases used synthetic base tables, migrations 0174–0176,
1,000 cases and 2,000 observations. They did not contain user data. The actual
review read functions were called with an administrator permission context;
SQLAlchemy statements were counted. Timings are single local observations,
not service-level targets. The first 50-row call includes ORM mapper warm-up.
The plans below omit all bind values. No 100k/500k run was performed.

| Path | PostgreSQL statements / ms | MariaDB 11.3.2 statements / ms |
| --- | --- | --- |
| 50 rows, first call | 8 / 453.35 | 8 / 458.11 |
| 100 rows | 8 / 13.15 | 8 / 13.07 |
| selective model, 19 rows | 8 / 15.47 | 8 / 8.42 |
| unselective model, 50 rows | 8 / 13.70 | 8 / 18.70 |
| offset 900, 50 rows | 8 / 11.61 | 8 / 12.40 |
| case detail | 4 / 7.79 | 4 / 7.64 |
| daily summary | 3 / 5.61 | 3 / 4.37 |
| compact 200 old observations | 6 / 46.83 | 6 / 43.74 |
| append observation and refresh aggregate | 12 / 15.18 | 12 / 12.79 |

On PostgreSQL the first-page row query used `ix_review_case_priority`; the
selective model query used `ix_review_day_model_time`, and the late
page used a sort and sequential scans. MariaDB used full scans for the small
unfiltered and late-page data, and `ix_review_day_model_time` for the
selective model query. These are optimizer choices on this small dataset, not
proof that an index will be selected or a latency maintained at scale.
Restricted-user visibility joins, concurrent scans, high offsets, selection
materialization throughput and realistic storage growth are not covered by
these measurements. The large-load runs remain explicitly unapproved and open.
The disposable databases were removed after measurement.

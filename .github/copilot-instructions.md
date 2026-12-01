# GUARD-REPA absolute project rules

- Never add hardcoded scientific metrics to dashboard source code.
- Dashboard values come only from validated artifacts in `dashboard/public/data/`.
- Fixture data is test-only and production builds must reject `manifest.fixture=true`.
- Permanent banner: `EKSPERIMENTAL — bukan sistem operasional`.
- Scenario Lab is permanently labeled: `ILUSTRASI — bukan hasil, bukan penghematan`.
- Forbidden claim words: "berhasil memprediksi", "penghematan", "mengurangi emisi".
- Every KPI and chart requires evidence class, denominators, and confidence interval.
- No-lookahead: every feature at time t excludes observations after t.
- Fit preprocessors and calibrators only on training folds.

# Pre-registration: second direction rule

Written and committed on 2026-12-18 **before** the rule was coded or run. The git
commit timestamp of this file is the proof. Whatever the results are, they will be
reported unchanged, and the rule will not be adjusted afterwards.

## Why a second rule

The first rule (the dashboard's price votes) was below the always-up baseline at
every horizon. The full-sample results hinted that SMH tended to bounce after
risk-off calls. That hint was seen on all the data, including 2020-today, so a rule
built on it would peek at the test period. It is **not** used here.

## The rule: 12-month time-series momentum

Taken from published research (Moskowitz, Ooi & Pedersen, "Time Series Momentum",
Journal of Financial Economics, 2012), not designed from this project's data.

- At each call date *t*, compute SMH's total return over the last 252 trading days
  (adjusted closes).
- Return > 0: **risk-on**, calling SMH up. Return <= 0: **risk-off**, calling SMH down.
  No neutral zone and no parameters to tune.

## How it is scored

- **Primary test:** next-month direction (21 trading days ahead), calls taken every
  21 trading days so periods don't overlap, **out-of-sample only: 2020-01-01 to today**.
- **Secondary (reported, not the headline):** next-week (5-day) and next-day horizons,
  and 2012-2019 for context.
- **Success criterion, fixed in advance:** out-of-sample next-month accuracy beats
  the always-up baseline on the same dates with z > 2. Any smaller edge is reported
  as "not distinguishable from luck".
- Same code as the first rule (`score_calls` in `src/backtest.py`): accuracy,
  always-up baseline, edge, z-score, and risk-on / risk-off hit rates.

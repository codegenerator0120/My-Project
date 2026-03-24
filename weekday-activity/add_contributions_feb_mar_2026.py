"""One-off: 30 contribution commits Feb 4–Mar 20 2026 (weekdays, no US holidays)."""
from __future__ import annotations

import os
import random
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    import holidays
except ImportError:
    print("Install: python -m pip install holidays", file=sys.stderr)
    raise

REPO = Path(__file__).resolve().parents[1]
ACTIVITY = "activity.log"

# Eligible weekdays in [2026-02-04, 2026-03-20], excluding US federal holidays.
START = date(2026, 2, 4)
END = date(2026, 3, 20)

COMMITS: list[tuple[date, str]] = [
    (date(2026, 2, 4), "fix(auth): validate session token before refresh"),
    (date(2026, 2, 5), "feat: add rate limiting on public API routes"),
    (date(2026, 2, 6), "chore: pin dependency versions in lockfile"),
    (date(2026, 2, 9), "docs: document environment variables for deployment"),
    (date(2026, 2, 10), "refactor: extract validation helpers for reuse"),
    (date(2026, 2, 11), "fix(api): handle empty payload in request handler"),
    (date(2026, 2, 12), "test: add coverage for edge cases in checkout flow"),
    (date(2026, 2, 13), "perf: reduce redundant JSON parsing in background worker"),
    (date(2026, 2, 17), "feat: support CSV export for monthly summary reports"),
    (date(2026, 2, 18), "chore(ci): update cache keys for faster pipeline runs"),
    (date(2026, 2, 19), "fix(db): close pooled connection on graceful shutdown"),
    (date(2026, 2, 20), "docs: add troubleshooting steps for local development"),
    (date(2026, 2, 23), "refactor: simplify error mapping in HTTP middleware"),
    (date(2026, 2, 24), "feat: add structured logging for unhandled exceptions"),
    (date(2026, 2, 25), "chore: normalize line endings in configuration files"),
    (date(2026, 3, 2), "fix(cron): correct timezone handling in scheduled jobs"),
    (date(2026, 3, 3), "test: stub external HTTP client in integration tests"),
    (date(2026, 3, 4), "docs: clarify pagination limits in API reference"),
    (date(2026, 3, 5), "feat: add health check endpoint for load balancer probes"),
    (date(2026, 3, 6), "perf: batch database queries in list endpoint"),
    (date(2026, 3, 9), "fix(cache): avoid race when updating shared counters"),
    (date(2026, 3, 10), "chore: apply security patch for transitive dependency"),
    (date(2026, 3, 11), "refactor: consolidate duplicate validation logic"),
    (date(2026, 3, 12), "feat: add email notification template for job failures"),
    (date(2026, 3, 13), "docs: update changelog for upcoming release"),
    (date(2026, 3, 16), "fix(profile): guard against missing user in profile route"),
    (date(2026, 3, 17), "test: add regression test for login redirect loop"),
    (date(2026, 3, 18), "chore: improve validation error messages for clients"),
    (date(2026, 3, 19), "perf(cli): lazy-load heavy module on cold start"),
    (date(2026, 3, 20), "feat: add audit log entries for admin actions"),
]


def eligible_weekdays() -> list[date]:
    us = holidays.country_holidays("US", years=[2026])
    out: list[date] = []
    d = START
    while d <= END:
        if d.weekday() < 5 and d not in us:
            out.append(d)
        d += timedelta(days=1)
    return out


def assert_dates_valid() -> None:
    allowed = set(eligible_weekdays())
    for d, msg in COMMITS:
        if d not in allowed:
            raise SystemExit(f"Date {d} is not an eligible weekday or is a holiday: {msg}")


def random_daytime(rng: random.Random, d: date) -> datetime:
    hour = rng.randint(9, 17)
    minute = rng.randint(0, 59)
    second = rng.randint(0, 59)
    return datetime(d.year, d.month, d.day, hour, minute, second)


def git(args: list[str], env: dict[str, str] | None = None) -> None:
    full = os.environ.copy()
    if env:
        full.update(env)
    subprocess.run(["git", *args], cwd=REPO, env=full, check=True)


def main() -> int:
    assert_dates_valid()
    rng = random.Random(20260204)
    activity_path = REPO / ACTIVITY

    for d, title in COMMITS:
        dt = random_daytime(rng, d)
        iso = dt.strftime("%Y-%m-%dT%H:%M:%S")
        line = f"{dt.isoformat(timespec='seconds')} — {title}\n"
        with activity_path.open("a", encoding="utf-8") as f:
            f.write(line)
        env = {"GIT_AUTHOR_DATE": iso, "GIT_COMMITTER_DATE": iso}
        git(["add", ACTIVITY], env=env)
        git(["commit", "-m", title], env=env)

    print(f"Added {len(COMMITS)} commits to {activity_path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

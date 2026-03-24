"""
Generate sparse Git commits on weekdays only, excluding US federal holidays.
Date range: configurable start (years back from today) through end (today,
N days ago, or N months ago), inclusive.
"""
from __future__ import annotations

import argparse
import calendar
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


SCRIPT_DIR = Path(__file__).resolve().parent
ACTIVITY_NAME = "activity.log"


def subtract_years(d: date, years: int) -> date:
    y = d.year - years
    try:
        return d.replace(year=y)
    except ValueError:
        return d.replace(year=y, month=2, day=28)


def subtract_months(d: date, months: int) -> date:
    """Calendar month subtraction; clamps day to last day of target month."""
    y, m = d.year, d.month
    m -= months
    while m <= 0:
        m += 12
        y -= 1
    last = calendar.monthrange(y, m)[1]
    day = min(d.day, last)
    return date(y, m, day)


def us_federal_holidays(years: range) -> holidays.HolidayBase:
    return holidays.country_holidays("US", years=years)


def eligible_weekdays(start: date, end: date) -> list[date]:
    """Weekdays that are not US federal holidays (incl. observed)."""
    years = range(start.year, end.year + 1)
    us = us_federal_holidays(years)
    out: list[date] = []
    d = start
    while d <= end:
        if d.weekday() < 5 and d not in us:
            out.append(d)
        d += timedelta(days=1)
    return out


def pick_commit_dates(
    eligible: list[date],
    *,
    seed: int | None,
    min_gap_business_days: int,
    max_gap_business_days: int,
) -> list[date]:
    """Sparse random selection: at least min_gap business days between commits."""
    if not eligible:
        return []
    rng = random.Random(seed)
    picked: list[date] = []
    i = rng.randint(0, min(8, len(eligible) - 1))
    while i < len(eligible):
        picked.append(eligible[i])
        gap = rng.randint(min_gap_business_days, max_gap_business_days)
        i += gap + rng.randint(0, 2)
    return picked


def random_daytime(rng: random.Random, d: date) -> datetime:
    hour = rng.randint(9, 16)
    minute = rng.randint(0, 59)
    second = rng.randint(0, 59)
    return datetime(d.year, d.month, d.day, hour, minute, second)


def run_git(
    repo_root: Path, args: list[str], env: dict[str, str] | None = None
) -> None:
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    subprocess.run(
        ["git", *args],
        cwd=repo_root,
        env=full_env,
        check=True,
    )


def ensure_repo(repo_root: Path, activity_file: Path) -> None:
    git_dir = repo_root / ".git"
    if not git_dir.exists():
        run_git(repo_root, ["init", "-b", "main"])
        run_git(repo_root, ["config", "user.email", "activity@local.invalid"])
        run_git(repo_root, ["config", "user.name", "Activity Log"])
    if not activity_file.exists():
        activity_file.write_text("", encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description="Backfill weekday, non-holiday Git commits.")
    p.add_argument(
        "--years",
        type=int,
        default=5,
        help="How many years back from today to start (default: 5)",
    )
    p.add_argument(
        "--until-days-ago",
        type=int,
        default=-1,
        metavar="N",
        help=(
            "End date is N calendar days before today (e.g. 7 = one week ago). "
            "Default -1: use --until-months-ago / today instead."
        ),
    )
    p.add_argument(
        "--until-months-ago",
        type=int,
        default=0,
        metavar="N",
        help="End date is N calendar months before today (0 = end today; default: 0)",
    )
    p.add_argument("--seed", type=int, default=None, help="RNG seed for reproducibility")
    p.add_argument(
        "--min-gap",
        type=int,
        default=5,
        help="Minimum business days between commits (default: 5)",
    )
    p.add_argument(
        "--max-gap",
        type=int,
        default=14,
        help="Maximum business days between commits (default: 14)",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print dates only, no git writes",
    )
    p.add_argument(
        "--repo",
        type=Path,
        default=SCRIPT_DIR,
        help="Git repository root (default: script directory). Use a writable path if init fails.",
    )
    args = p.parse_args()
    repo_root = args.repo.resolve()

    today = date.today()
    start = subtract_years(today, args.years)
    if args.until_days_ago >= 0:
        end = today - timedelta(days=args.until_days_ago)
    elif args.until_months_ago > 0:
        end = subtract_months(today, args.until_months_ago)
    else:
        end = today
    if start > end:
        print(
            f"Invalid range: start {start} is after end {end}.",
            file=sys.stderr,
        )
        return 1

    eligible = eligible_weekdays(start, end)
    commit_dates = pick_commit_dates(
        eligible,
        seed=args.seed,
        min_gap_business_days=args.min_gap,
        max_gap_business_days=args.max_gap,
    )

    print(f"Range: {start} .. {end} ({len(eligible)} eligible weekdays)")
    print(f"Commits to create: {len(commit_dates)}")

    if args.dry_run:
        for d in commit_dates[:20]:
            print(f"  {d}")
        if len(commit_dates) > 20:
            print(f"  ... and {len(commit_dates) - 20} more")
        return 0

    activity_file = repo_root / ACTIVITY_NAME
    ensure_repo(repo_root, activity_file)
    rng = random.Random(args.seed)

    for i, d in enumerate(commit_dates):
        dt = random_daytime(rng, d)
        iso = dt.strftime("%Y-%m-%dT%H:%M:%S")
        line = f"{dt.isoformat(timespec='seconds')} — update {i + 1}\n"
        with activity_file.open("a", encoding="utf-8") as f:
            f.write(line)
        env = {
            "GIT_AUTHOR_DATE": iso,
            "GIT_COMMITTER_DATE": iso,
        }
        run_git(repo_root, ["add", ACTIVITY_NAME], env=env)
        run_git(
            repo_root,
            ["commit", "-m", f"chore: activity update {i + 1}"],
            env=env,
        )

    print(f"Done. Repository: {repo_root}")
    print("Push when ready: git push -u origin main")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

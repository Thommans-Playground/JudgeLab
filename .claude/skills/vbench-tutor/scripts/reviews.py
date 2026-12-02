#!/usr/bin/env python3
"""What to review: read learning/tutor-log.md and list the current state of every test.

    python3 .claude/skills/vbench-tutor/scripts/reviews.py          # due, to retry, upcoming
    python3 .claude/skills/vbench-tutor/scripts/reviews.py --all    # also every passed test

The latest row for a test is its current state. Order of the output:
  RETRY     latest result is No-go or Paused (a gap to close, whatever its date)
  DUE       a Go whose next review date has arrived, oldest first
  UPCOMING  a Go that is not due yet
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

LOG = Path(__file__).resolve().parents[4] / "learning" / "tutor-log.md"
COLUMNS = (
    "date",
    "test",
    "criterion",
    "purpose",
    "mapping",
    "prediction",
    "result",
    "note",
    "next",
)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def latest_rows(text: str) -> dict[str, dict[str, str]]:
    """{test: its latest row}; a later row replaces an earlier one."""
    rows = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != len(COLUMNS) or not DATE.match(cells[0]):
            continue
        row = dict(zip(COLUMNS, cells, strict=True))
        rows[row["test"]] = row
    return rows


def show(title: str, rows: list[dict[str, str]], today: date, extra: str = "") -> None:
    print(f"{title} ({len(rows)})")
    for row in rows:
        due = DATE.search(row["next"])
        when = ""
        if due:
            days = (date.fromisoformat(due.group()) - today).days
            when = f"due {due.group()}" + (f", {-days}d overdue" if days < 0 else "")
        print(f"  {row['result']:<7} {row['test'][:58]:<58} {row['criterion']:<10} {when}")
        if extra == "note":
            print(f"          gap/note: {row['note'][:110]}")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--all", action="store_true", help="also list every test that is not due")
    parser.add_argument(
        "--today", default=date.today().isoformat(), help="pretend today is YYYY-MM-DD"
    )
    args = parser.parse_args()
    if not LOG.exists():
        print(f"no tutor log at {LOG}", file=sys.stderr)
        return 1
    today = date.fromisoformat(args.today)
    rows = latest_rows(LOG.read_text(encoding="utf-8"))

    def due_date(row):
        match = DATE.search(row["next"])
        return date.fromisoformat(match.group()) if match else date.max

    retry = [r for r in rows.values() if r["result"] in ("No-go", "Paused")]
    go = [r for r in rows.values() if r["result"] == "Go"]
    due = sorted((r for r in go if due_date(r) <= today), key=due_date)
    upcoming = sorted((r for r in go if due_date(r) > today), key=due_date)

    print(f"Tutor reviews, {today}: {len(go)} Go, {len(retry)} to retry, {len(due)} due\n")
    show("RETRY: close the gap first", retry, today, extra="note")
    show("DUE: review these, oldest first (about three per sitting)", due, today)
    if args.all:
        show("UPCOMING", upcoming, today)
    elif upcoming:
        print(f"UPCOMING ({len(upcoming)}): next on {due_date(upcoming[0])}; use --all to list\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

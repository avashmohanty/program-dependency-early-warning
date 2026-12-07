"""Early-warning for cross-team dependencies that threaten the critical path.

Reads a dependency register (CSV) and flags dependencies whose need-by date
is within a warning window and whose confirmed date is missing or later than
the need-by date. Dependencies on the critical path are escalated first.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

REQUIRED_COLUMNS = [
    "dep_id",
    "provider_team",
    "consumer_team",
    "description",
    "need_by",
    "confirmed_date",
    "on_critical_path",
    "last_checked",
]
WARNING_WINDOW_DAYS = 21
STALE_CHECK_DAYS = 14


class DependencyFormatError(ValueError):
    pass


@dataclass
class Dependency:
    dep_id: str
    provider_team: str
    consumer_team: str
    description: str
    need_by: date
    confirmed_date: date | None
    on_critical_path: bool
    last_checked: date


def _date(value: str, field: str, line_no: int) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise DependencyFormatError(f"line {line_no}: bad {field} '{value}'") from exc


def load_dependencies(path: Path) -> list[Dependency]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise DependencyFormatError(f"missing columns: {sorted(missing)}")
        deps: list[Dependency] = []
        for line_no, rec in enumerate(reader, start=2):
            confirmed_raw = rec["confirmed_date"].strip()
            crit = rec["on_critical_path"].strip().lower()
            if crit not in {"yes", "no"}:
                raise DependencyFormatError(f"line {line_no}: on_critical_path must be yes/no")
            deps.append(
                Dependency(
                    dep_id=rec["dep_id"].strip(),
                    provider_team=rec["provider_team"].strip(),
                    consumer_team=rec["consumer_team"].strip(),
                    description=rec["description"].strip(),
                    need_by=_date(rec["need_by"], "need_by", line_no),
                    confirmed_date=_date(confirmed_raw, "confirmed_date", line_no) if confirmed_raw else None,
                    on_critical_path=crit == "yes",
                    last_checked=_date(rec["last_checked"], "last_checked", line_no),
                )
            )
    return deps


def assess(dep: Dependency, today: date) -> str:
    """Return one of: OK, UNCONFIRMED, AT_RISK, LATE, STALE."""
    if dep.confirmed_date is not None and dep.confirmed_date <= dep.need_by:
        return "OK"
    days_to_need = (dep.need_by - today).days
    if days_to_need < 0:
        return "LATE"
    if (today - dep.last_checked).days > STALE_CHECK_DAYS:
        return "STALE"
    if dep.confirmed_date is None:
        return "UNCONFIRMED" if days_to_need <= WARNING_WINDOW_DAYS else "OK"
    return "AT_RISK"


def report(deps: list[Dependency], today: date) -> dict:
    flagged = []
    for d in deps:
        status = assess(d, today)
        if status == "OK":
            continue
        flagged.append(
            {
                "dep_id": d.dep_id,
                "provider": d.provider_team,
                "consumer": d.consumer_team,
                "status": status,
                "critical_path": d.on_critical_path,
                "days_to_need": (d.need_by - today).days,
            }
        )
    # critical-path items first, then soonest need-by
    flagged.sort(key=lambda x: (not x["critical_path"], x["days_to_need"]))
    return {"as_of": today.isoformat(), "total": len(deps), "flagged": flagged}


def to_markdown(rep: dict) -> str:
    lines = [
        f"# Dependency early-warning - {rep['as_of']}",
        "",
        f"Dependencies tracked: {rep['total']}; flagged: {len(rep['flagged'])}",
        "",
    ]
    if not rep["flagged"]:
        lines.append("- No dependencies flagged")
    for f in rep["flagged"]:
        cp = " [CRITICAL PATH]" if f["critical_path"] else ""
        lines.append(
            f"- {f['dep_id']}{cp}: {f['status']} - {f['provider']} -> {f['consumer']}, "
            f"need-by in {f['days_to_need']} days"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: deps.py <dependencies.csv> <YYYY-MM-DD>")
        return 2
    today = _date(argv[2], "as_of", 0)
    print(to_markdown(report(load_dependencies(Path(argv[1])), today)))
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv))

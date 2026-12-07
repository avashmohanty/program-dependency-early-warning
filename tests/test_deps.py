from datetime import date
from pathlib import Path

import pytest

from src.deps import Dependency, DependencyFormatError, assess, load_dependencies, report

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_dependencies.csv"
TODAY = date(2026, 12, 2)


def _dep(**kw):
    base = dict(
        dep_id="X",
        provider_team="P",
        consumer_team="C",
        description="d",
        need_by=date(2026, 12, 20),
        confirmed_date=None,
        on_critical_path=False,
        last_checked=TODAY,
    )
    base.update(kw)
    return Dependency(**base)


def test_loads_sample():
    assert len(load_dependencies(SAMPLE)) == 10


def test_confirmed_on_time_is_ok():
    assert assess(_dep(confirmed_date=date(2026, 12, 10)), TODAY) == "OK"


def test_past_need_by_unconfirmed_is_late():
    assert assess(_dep(need_by=date(2026, 12, 1)), TODAY) == "LATE"


def test_unconfirmed_inside_window_flagged():
    assert assess(_dep(need_by=date(2026, 12, 15)), TODAY) == "UNCONFIRMED"


def test_unconfirmed_outside_window_is_ok():
    assert assess(_dep(need_by=date(2027, 1, 30)), TODAY) == "OK"


def test_confirmed_after_need_by_is_at_risk():
    assert assess(_dep(confirmed_date=date(2026, 12, 25)), TODAY) == "AT_RISK"


def test_stale_check_flagged():
    assert assess(_dep(last_checked=date(2026, 10, 1)), TODAY) == "STALE"


def test_critical_path_sorted_first():
    deps = [
        _dep(dep_id="A", need_by=date(2026, 12, 5)),
        _dep(dep_id="B", need_by=date(2026, 12, 15), on_critical_path=True),
    ]
    rep = report(deps, TODAY)
    assert rep["flagged"][0]["dep_id"] == "B"


def test_bad_flag_rejected(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text(
        "dep_id,provider_team,consumer_team,description,need_by,confirmed_date,on_critical_path,last_checked\n"
        "D1,P,C,x,2026-12-10,,maybe,2026-12-01\n",
        encoding="utf-8",
    )
    with pytest.raises(DependencyFormatError):
        load_dependencies(f)

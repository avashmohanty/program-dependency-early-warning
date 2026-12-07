# Late-Surfacing Cross-Team Dependencies: Early-Warning Register

![Sample output](examples/sample_output.png)

Text version: [examples/sample_output.md](examples/sample_output.md)


Flags cross-team dependencies that threaten the schedule before they become slips.

## Problem

Across almost every program, regardless of industry, the same failure repeats: a dependency owned by another team (a data feed, a vendor build, a security sign-off, a licence) is not confirmed until the week it is needed. By then the critical path has already moved. Dependency registers exist in most programs, but they are rarely checked against need-by dates, and nobody is alerted when a confirmation is missing or a check has gone stale.

## Approach

A dependency-free Python tool reads a dependency register (one row per dependency) and classifies each item as of a chosen date:

- LATE: need-by date has passed and no confirmation exists.
- AT_RISK: confirmed date is later than the need-by date.
- UNCONFIRMED: no confirmation yet and need-by falls inside a 21-day warning window.
- STALE: the dependency has not been checked for more than 14 days.
- OK: confirmed on time, or unconfirmed but far from need-by.

Critical-path items sort first, then by soonest need-by date.

```
python src/deps.py data/sample_dependencies.csv 2026-12-02
```

## Measured result

Measured on the sanitized sample register in this repo (10 dependencies, synthetic):

- Test suite: 9 tests covering each status, the sort order, and input validation.
- On the sample as of 2026-12-02, the tool flags the dependencies that a weekly review would need to chase.
- Manual baseline: not benchmarked. The register review is a short weekly task; the tool replaces the manual date check, not the conversation with the provider team.

No speed or accuracy claim beyond the sample is made here. Replace the sample with your own register to measure in your context.

## Running the tests

```
pip install -r requirements.txt
pytest
```

## Files

- `src/deps.py` - loader, status logic, report and Markdown renderer
- `tests/test_deps.py` - unit tests
- `data/sample_dependencies.csv` - sanitized sample register
- `push.sh` - pushes this repo to `github.com/avashmohanty`

## Audience

Program and PMO leads, delivery managers, and consulting teams in health, consumer products, automotive and transport, freight operations, and banking. Any program with cross-team dependencies can use the same register format.

## License

MIT. See [LICENSE](LICENSE).

"""Causality (no look-ahead) test.

All catalogue events that become available after the cutoff are deleted, and each policy is
re-run over the whole 2026 control period in the main scenario (b=1, K=3, rmax=2, gamma=0.9).
Decisions and daily states up to the cutoff must coincide with those of the full-history run.

core.run() refuses periods that extend beyond the last observed event (a data-coverage guard).
To keep the full period, one inert marker event is appended on the last day: a 'date_modified'
record for an identifier that is never active, which run() ignores by construction.
Usage: python verification/verify_causality.py
"""
from datetime import date, datetime, timezone
from common import core, load, PERIODS, RMAX

CUTOFF = date(2026, 6, 28)  # Sunday


def main():
    events = load()
    start, end = PERIODS[2026]
    kept = [e for e in events if e[0] <= CUTOFF]
    marker = (end, datetime(end.year, end.month, end.day, tzinfo=timezone.utc), 'NO-SUCH-CVE', 'date_modified', end)
    truncated = kept + [marker]
    print(f'Deleted events after {CUTOFF}: {len(events) - len(kept)}')
    n = (CUTOFF - start).days + 1
    ok = True
    for p in core.POLICIES:
        full = core.run(events, start, end, 1, 3, RMAX, 0.9, p)
        part = core.run(truncated, start, end, 1, 3, RMAX, 0.9, p)
        a = [d for d in full['decisions'] if d['day'] <= str(CUTOFF)]
        b = [d for d in part['decisions'] if d['day'] <= str(CUTOFF)]
        same = a == b and full['trace'][:n] == part['trace'][:n]
        ok &= same
        print(f'{p:<22} decisions up to {CUTOFF}: {len(a)}  identical: {same}')
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()

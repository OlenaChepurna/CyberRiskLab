"""Reproduces Tables 1-3, the 112 main runs and the 120-run reserve scan.

Usage: python verification/reproduce_results.py
Writes CSV files to verification/output/ and prints the tables.
"""
import csv
import statistics
from collections import defaultdict
from datetime import timedelta
from common import core, load, OUT, PERIODS, RMAX, SCENARIOS

FIELDS = ['period', 'b', 'K', 'rmax', 'gamma', 'policy', 'arrivals', 'completed', 'cancelled',
          'remaining', 'missed', 'overdue_days', 'exposure_days', 'reserve_used', 'reserve_budget']


def check_invariants(r, k):
    assert r['arrivals'] == r['completed'] + r['cancelled'] + r['remaining']
    assert r['overdue_days'] == sum(z['overdue'] for z in r['trace'])
    assert r['exposure_days'] == sum(z['backlog'] for z in r['trace'])
    assert len({z['episode'] for z in r['decisions']}) == r['completed']
    for i in range(0, len(r['trace']), 7):
        assert sum(z['reserve_used'] for z in r['trace'][i:i + 7]) <= k
    assert all(z['arrival'] <= z['day'] for z in r['decisions'])


def row(year, b, k, g, r):
    return dict(period=year, b=b, K=k, rmax=RMAX, gamma=g, **{f: r[f] for f in FIELDS[6:] if f != 'policy'},
                policy=r['policy'])


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def weekly_arrivals(events, start, end):
    per_day = defaultdict(int)
    for d, _, _, kind, _ in events:
        if kind in ('added', 'reappeared'):
            per_day[d] += 1
    weeks, d = [], start
    while d <= end:
        weeks.append(sum(per_day[d + timedelta(days=j)] for j in range(7)))
        d += timedelta(days=7)
    return weeks


def main():
    events = load()
    print(f'Events: {len(events)}')
    print('\nTable 1. Weekly arrivals')
    for year, (a, z) in PERIODS.items():
        w = weekly_arrivals(events, a, z)
        print(f'{year}: weeks={len(w)} total={sum(w)} mean={statistics.mean(w):.2f} '
              f'var={statistics.variance(w):.2f} median={statistics.median(w):g} '
              f'q0.9={core.quantile_upper(w, 0.9)} max={max(w)}')

    main_rows = []
    for year, (a, z) in PERIODS.items():
        for b, k, g in SCENARIOS:
            for r in core.compare(events, a, z, b, k, RMAX, g):
                check_invariants(r, k)
                main_rows.append(row(year, b, k, g, r))
    write('main_runs_112.csv', main_rows)
    print(f'\nMain runs: {len(main_rows)} (all invariant checks passed)')

    print('\nTable 2. Main scenario b=1, K=3, rmax=2, gamma=0.9')
    for x in main_rows:
        if (x['b'], x['K'], x['gamma']) == (1, 3, 0.9):
            print(x['period'], f"{x['policy']:<22}", 'C', x['completed'], 'B', x['remaining'], 'M', x['missed'],
                  'T', x['overdue_days'], 'E', x['exposure_days'], 'Z', x['reserve_used'])

    print('\nTable 3. Quantile level, 2026, b=1, K=3')
    for x in main_rows:
        if x['period'] == 2026 and (x['b'], x['K']) == (1, 3) and x['policy'] in ('Adaptive EDF', 'Rolling optimization'):
            print(f"{x['policy']:<22}", x['gamma'], 'M', x['missed'], 'T', x['overdue_days'], 'E', x['exposure_days'],
                  'Z', x['reserve_used'], 'B', x['remaining'])

    scan = []
    for year, (a, z) in PERIODS.items():
        for k in range(15):
            for r in core.compare(events, a, z, 1, k, RMAX, 0.9):
                check_invariants(r, k)
                scan.append(row(year, 1, k, 0.9, r))
    write('reserve_scan_120.csv', scan)
    print(f'\nReserve scan b=1, K=0..14: {len(scan)} runs')
    for year in PERIODS:
        for p in core.POLICIES:
            hit = next((x for x in scan if x['period'] == year and x['policy'] == p and x['missed'] == 0), None)
            if hit:
                print(year, f'{p:<22}', 'min K for M=0:', hit['K'], 'Z', hit['reserve_used'], 'B', hit['remaining'])


if __name__ == '__main__':
    main()

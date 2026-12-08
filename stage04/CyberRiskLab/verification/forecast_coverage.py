"""Coverage and quantile (pinball) loss of the empirical 0.9-quantile forecast, 2026, Monday-Saturday.

The forecast for day j of a week is the upper empirical quantile of arrivals in the rest of
the week (days j+1..Sunday) over all previous full weeks, exactly as in core.run().
Sunday is excluded: the remaining-week arrivals are zero by definition.
Usage: python verification/forecast_coverage.py
"""
from collections import defaultdict
from datetime import timedelta
from common import core, load, PERIODS

GAMMA = 0.9


def main():
    events = load()
    count = defaultdict(int)
    for d, _, _, kind, _ in events:
        if kind in ('added', 'reappeared'):
            count[d] += 1
    earliest = min(e[0] for e in events)
    first_mon = earliest + timedelta(days=(-earliest.weekday()) % 7)
    start, end = PERIODS[2026]
    hits = [0] * 6
    total = 0
    loss = 0.0
    week = start
    while week <= end:
        for wd in range(6):
            past, w = [], first_mon
            while w + timedelta(days=6) < week:
                past.append(sum(count[w + timedelta(days=j)] for j in range(wd + 1, 7)))
                w += timedelta(days=7)
            q = core.quantile_upper(past, GAMMA)
            y = sum(count[week + timedelta(days=j)] for j in range(wd + 1, 7))
            hits[wd] += y <= q
            loss += max(GAMMA * (y - q), (GAMMA - 1) * (y - q))
            total += 1
        week += timedelta(days=7)
    print(f'Coverage Mon-Sat: {sum(hits)}/{total} = {100 * sum(hits) / total:.2f}%')
    print('By weekday (Mon..Sat):', hits)
    print(f'Mean quantile loss: {loss / total:.4f}')


if __name__ == '__main__':
    main()

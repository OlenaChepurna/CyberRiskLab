"""Exhaustive check of the rolling-horizon optimizer on real queue states.

For every optimizer call with 1-4 queued tasks in the reserve scan (b=1, K=0..14, rmax=2,
gamma=0.9, both periods), all feasible assignments are enumerated and the optimizer's
first-day decision is checked to belong to the set of lexicographically optimal ones.
Repeated states are not independent observations.
Usage: python verification/verify_optimizer_bruteforce.py
"""
import itertools
from datetime import timedelta
from common import core, load, PERIODS, RMAX


def optimal_first_days(jobs, t, b, k, rmax, lim):
    ids = sorted(jobs)
    H = 7 - t.weekday()
    best, valid = None, set()
    for assignment in itertools.product(range(H + 1), repeat=len(ids)):
        use = [max(0, assignment.count(h) - b) for h in range(H)]
        if sum(use) > k or use[0] > min(lim, rmax) or max(use) > rmax:
            continue
        m = T = E = 0
        for ep, h in zip(ids, assignment):
            _, due, missed = jobs[ep]
            late = sum(t + timedelta(days=q) >= due for q in range(h))
            m += bool(late and not missed)
            T += late
            E += h
        score = (m, T, E, sum(use))
        first = tuple(ep for ep, h in zip(ids, assignment) if h == 0)
        if best is None or score < best:
            best, valid = score, {first}
        elif score == best:
            valid.add(first)
    return valid


def main():
    events = load()
    calls = []
    original = core.optimize

    def spy(jobs, t, b, k, rmax, lim):
        result = original(jobs, t, b, k, rmax, lim)
        if 1 <= len(jobs) <= 4:
            calls.append((dict(jobs), t, b, k, rmax, lim, tuple(result)))
        return result

    core.optimize = spy
    for a, z in PERIODS.values():
        for k in range(15):
            core.run(events, a, z, 1, k, RMAX, 0.9, 'Rolling optimization')
    core.optimize = original
    failures = [c for c in calls if c[6] not in optimal_first_days(*c[:6])]
    print(f'Optimizer calls with 1-4 tasks: {len(calls)}')
    print(f'Failures: {len(failures)}')
    raise SystemExit(1 if failures else 0)


if __name__ == '__main__':
    main()

"""Shared settings for the verification scripts (paper: Chepurna, Kukharenko, Rohovska, 2026)."""
import sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import core  # noqa: E402

DATA = ROOT / 'data' / '03_02_KEV_catalogue_events.csv'
OUT = ROOT / 'verification' / 'output'
PERIODS = {
    2025: (date(2025, 2, 3), date(2025, 12, 28)),   # calibration, 47 full weeks
    2026: (date(2026, 1, 5), date(2026, 11, 29)),   # control, 47 full weeks
}
RMAX = 2
GRID = [(0, 7), (0, 10), (0, 14), (1, 0), (1, 3), (1, 7), (1, 14), (2, 0), (2, 3), (2, 7)]
SCENARIOS = [(b, k, 0.9) for b, k in GRID] + [(1, 3, 0.5), (1, 3, 0.75), (0, 7, 0.5), (0, 7, 0.75)]


def load():
    return core.load_events(DATA)

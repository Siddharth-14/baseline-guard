"""PJM Winter Peak Load (WPL) under both methods, from hourly load.

Computes readings only: never writes, edits or proposes a registration value.
Rule source and open questions: core/RULES.md.

Hours are Eastern Prevailing Time, hour-ending. `hours[0]` is HE1 and `hours[8]`
is HE9 (08:00-09:00). `days` maps the five winter peak dates to 24 values each.
"""
from fractions import Fraction

WINDOW = range(7, 22)  # HE7..HE21 inclusive
EXCLUSION_SHARE = Fraction(35, 100)
MAX_EXCLUDED = 2
PEAK_DAYS = 5


def window_peak(hours):
    return max(hours[he - 1] for he in WINDOW)


def window_mean(hours):
    return sum(hours[he - 1] for he in WINDOW) / len(WINDOW)


def he9(hours):
    return hours[8]


def _wpl(days, test, value):
    if len(days) != PEAK_DAYS:
        raise ValueError(f"WPL needs exactly {PEAK_DAYS} peak days, got {len(days)}")
    for date, hours in days.items():
        if len(hours) != 24 or any(h is None or not h >= 0 for h in hours):
            raise ValueError(f"{date}: need 24 non-negative hourly values")

    # Exact decimals, so a day sitting exactly on 35% is never excluded by float noise.
    exact = {d: [Fraction(str(h)) for h in hours] for d, hours in days.items()}
    tested = {d: test(h) for d, h in exact.items()}
    cutoff = EXCLUSION_SHARE * sum(tested.values()) / PEAK_DAYS
    eligible = sorted(d for d, v in tested.items() if v < cutoff)

    values = {d: value(h) for d, h in exact.items()}
    # Three or more eligible days: Manual 18 points to other data, it does not say which two to drop.
    fallback = len(eligible) > MAX_EXCLUDED
    excluded = [] if fallback else eligible
    kept = [v for d, v in values.items() if d not in excluded]

    return {
        "wpl": None if fallback else float(sum(kept) / len(kept)),
        "all_five": float(sum(values.values()) / PEAK_DAYS),
        "eligible": eligible,
        "excluded": excluded,
        "fallback_required": fallback,
        "cutoff": float(cutoff),
        "day_values": {d: float(v) for d, v in values.items()},
        "day_test_values": {d: float(v) for d, v in tested.items()},
    }


def wpl_earlier(days):
    """Through DY 2026/27: mean of each day's max HE7-21 load; 35% test on the HE7-21 average."""
    return _wpl(days, test=window_mean, value=window_peak)


def wpl_new(days):
    """From DY 2027/28: mean of HE9 load; 35% test on the HE9 load itself."""
    return _wpl(days, test=he9, value=he9)

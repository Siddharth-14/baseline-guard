# Rules as implemented, and what the text does not settle

Source: Voltus presentation to the PJM Market Implementation Committee, 7 October 2026,
["Calculation of Winter Peak Load When Curtailed"](https://www.pjm.com/-/media/DotCom/committees-groups/committees/mic/2026/20261007/20261007-item-05-3---winter-peak-load-calculation---presentation---voltus.pdf).
Slide 14 quotes PJM Manual 18 section 4.3.7. This project works from that quotation, not from the
manual itself, and the deck is linked rather than copied.

## The two methods

| | Through DY 2026/27 ("earlier") | From DY 2027/28 ("new") |
|---|---|---|
| Value taken from each of five winter peak days | highest hourly load in HE7-HE21 | load in HE9 |
| WPL | average of those values | average of those values |
| Quantity tested against 35% | that day's HE7-HE21 **average** | that day's **HE9** load |
| Compared with | 35% of the HE7-HE21 average over all five days | 35% of the HE9 average over all five days |
| Days that may be excluded | up to two | up to two |

**The 35% test is different for each method.** The one-line version ("a day whose HE7-21 average is
below 35% of the five-day average") is the earlier rule only. For 2027/28 onward the quoted text
tests "usage in hour ending 9:00 EPT on a winter 5 coincident peak day". `core/wpl.py` applies each
test to its own method.

A consequence worth seeing: the new test is relative to an average that includes the curtailed days.
If a site is curtailed in HE9 on four of five days, the average falls with it and none of those days
is below 35% of it (`tests/test_wpl.py`).

## Open points, and what this code does

| # | The quoted text leaves open | What the code does |
|---|---|---|
| 1 | Days "may be excluded": it is permitted, not required, and does not say who decides. | Excludes every eligible day when there are one or two, and reports the all-five average beside it. |
| 2 | In the earlier method the test (average) and the value (peak) differ, so excluding an eligible day with a high one-hour spike would *lower* the figure. A filer might keep it. | Same as 1. Both figures are in the output. |
| 3 | Three or more eligible days: the text points to the most recent December-February data "upon PJM verification", then to alternative data. It does not say which two days to drop. | Computes **no** figure (`fallback_required`). It does not pick days or fetch a substitute winter. |
| 4 | Which winter counts as "most recent" in that fallback depends on when the registration is filed. | Not resolved. |
| 5 | Whether the five-day average includes the day being tested, and whether it is recalculated after an exclusion. | Reads "all five such peak days" literally: all five, calculated once. |
| 6 | The new-method sentence drops the earlier words "and corresponding peak demand values". | Reads an excluded day as dropping its HE9 value. |
| 7 | Rounding. | None. Exact decimals for the test, one or two decimals on screen. |
| 8 | A day exactly at 35%. | "Below" is strict, so it stays in. |

Not ambiguous, but easy to get wrong: December-February never crosses a daylight-saving change, so
HE9 is 08:00-09:00 EST on every winter peak day.

## What the comparison means

A registration for DY 2027/28 looks back two delivery years, to winter 2025/26. DY 2026/27 uses
winter 2024/25 and the earlier method. This tool runs **both methods on each winter** so the effect of
the method change shows on the same load. The new-method figure for 2024/25 and the earlier-method
figure for 2025/26 are comparisons; no delivery year uses them.

## Out of scope

Zonal weather adjustment, loss factor, nominated capacity, and any add-back of curtailed load. The
tool computes metered readings under each method. It never edits or proposes a registration value.

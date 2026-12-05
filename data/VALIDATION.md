# Synthetic data: validation report

Run 5 December 2026 with the `data:validate-data` checklist, before labeling and before any model run.

**Assessment: share with caveats.**

## Checks that passed

- 2,880 hourly values (12 sites x 10 days x 24), no nulls or negatives. 25 dispatch entries and 61
  notes with unique IDs and well-formed times.
- Regenerating from seed `20261205` reproduces the committed files exactly (`tests/`).
- The low-day screen flags exactly the 40 planted days.
- Planted traps have the structure they claim: ramp-back (dispatch over by 8:00, HE9 still low) 3;
  time zone (entered window misses HE9, shifted five hours it covers it) 2; late log entry 3;
  shutdown during a dispatch 3; no explanation 4; voluntary price response, doubtful record,
  dispatch in other hours and advisory only, 1 each.
- Both WPL methods recomputed by a second, separate implementation for all 24 site-winters: no mismatches.
- No trap name or planting tag appears in any model input.

## Issues

| Severity | Issue |
|---|---|
| High | One author wrote the data, the notes, the labels, the prompt and the keyword baseline. |
| Medium | The separation is cleaner than real meter data: flagged days read at most 60% of typical HE9 and all others at least 94%, so any threshold between them picks the same days. |
| Medium | Sites carry no zone, so load management windows differ between sites on the same day. |
| Medium | Part of every change between methods is load shape (daily peak against 9:00), 1-4% even at sites with no low day that winter. It is not all curtailment. |
| Low | 29 of the 30 labeled days fall in winter 2025/26. |

## Caveats that travel with any number from this data

- Every site, load, dispatch and note is invented.
- The 2025/26 dates are the five peak days the source deck names; the 2024/25 dates are placeholders.

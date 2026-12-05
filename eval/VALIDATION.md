# Eval numbers: validation report

Run 5 December 2026 with the `data:validate-data` checklist.

**Assessment: share with caveats.** The arithmetic checks out. What the numbers can support is narrow.

## Checks that passed

- A separate recount from the raw files (`outputs.json`, `labels.json`, notes and log), without the
  scoring code, reproduces accuracy, false `pjm_dispatch` calls, PJM days found, both confusion
  matrices and the quote count.
- Denominators: 30 labeled days; 21 are not `pjm_dispatch`; 9 are. Confusion rows sum to the label
  counts (9, 6, 9, 6).
- A second run of the model over all 40 low days gave identical labels and quotes.
- Always answering the most common label would score 9 of 30.

## Issues

| Severity | Issue |
|---|---|
| High | Rules 24/30 against model 22/30 is not a real difference at this size: only the model is wrong on 7 days, only the rules on 5 (exact McNemar p = 0.77). |
| High | One author wrote data, notes, labels, prompt and rules. The rule writer knew the vocabulary of the notes, which favours the baseline. |
| Medium | "0 false PJM calls" cannot be read alone: the model also found only 4 of 9 real PJM days, usually answering `site_driven`. |
| Medium | The quote check proves a quote exists, not that it supports the label or concerns that day. In 3 of the 8 misses the model leans on a note about the previous day. |
| Low | The gather step includes the previous day's notes. Narrowing it now would be tuning on the scored days, so it is left for a fresh label set. |

## One change made before scoring

A format fault seen on the 10 unlabeled days (quote lists padded with "n/a") led to one added
sentence in the prompt. It was committed before the model saw any labeled day.

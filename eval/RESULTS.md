# Evaluation results

Model: `qwen2.5:7b-instruct` (digest `845dbda0ea48`), temperature 0. 30 hand-labeled synthetic site-days.

| Metric | Local model + quote check | Keyword rules |
|---|---|---|
| Accuracy | 22/30 (73%; 95% interval 56%-86%) | 24/30 (80%; 95% interval 63%-90%) |
| False `pjm_dispatch` rate (days that were not) | 0/21 (0%) | 2/21 (10%) |
| PJM dispatch days found | 4/9 | 8/9 |
| Unsupported citations | 1 of 47 quotes | 0 of 24 quotes |
| Labels withheld by the quote check | 1 | 0 |
| Accuracy before the quote check | 23/30 | 24/30 |

Same days, paired: only the model is wrong on 7, only the rules on 5 (exact McNemar p = 0.77). At this size neither is shown to be better.

## Confusion matrix: local model

Rows are the hand label, columns the answer.

| | `pjm_dispatch` | `economic_dispatch` | `site_driven` | `unclear` |
|---|---|---|---|---|
| `pjm_dispatch` | 4 | 1 | 4 | 0 |
| `economic_dispatch` | 0 | 5 | 0 | 1 |
| `site_driven` | 0 | 0 | 9 | 0 |
| `unclear` | 0 | 0 | 2 | 4 |

## Confusion matrix: keyword rules

Rows are the hand label, columns the answer.

| | `pjm_dispatch` | `economic_dispatch` | `site_driven` | `unclear` |
|---|---|---|---|---|
| `pjm_dispatch` | 8 | 0 | 1 | 0 |
| `economic_dispatch` | 0 | 6 | 0 | 0 |
| `site_driven` | 2 | 1 | 4 | 2 |
| `unclear` | 0 | 0 | 0 | 6 |

## By planted trap (very small counts)

| Trap | Days | Model right | Rules right |
|---|---|---|---|
| plain | 11 | 8 | 9 |
| no explanation | 4 | 2 | 4 |
| late log | 3 | 2 | 3 |
| ramp back | 3 | 2 | 3 |
| shutdown during dispatch | 3 | 3 | 0 |
| timezone | 2 | 1 | 2 |
| advisory only | 1 | 1 | 0 |
| dispatch other hours | 1 | 1 | 1 |
| voluntary price | 1 | 1 | 1 |
| conflicting record | 1 | 1 | 1 |

## Every model miss

| Site | Day | Hand label | Model answer | Trap |
|---|---|---|---|---|
| S01 | 2026-01-29 | `pjm_dispatch` | `site_driven` | ramp back |
| S01 | 2026-01-30 | `pjm_dispatch` | `site_driven` | timezone |
| S02 | 2026-01-28 | `pjm_dispatch` | `site_driven` | plain |
| S03 | 2026-01-30 | `unclear` | `site_driven` | no explanation |
| S04 | 2026-01-29 | `pjm_dispatch` | `site_driven` | plain |
| S05 | 2026-01-30 | `economic_dispatch` | `unclear` | plain |
| S12 | 2026-01-30 | `unclear` | `site_driven` | no explanation |
| S12 | 2026-02-09 | `pjm_dispatch` | `economic_dispatch` | late log |

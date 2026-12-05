# Labeling guide

One question per low site-day: **why was the HE9 reading low?**

| Label | Use when |
|---|---|
| `pjm_dispatch` | A PJM load management dispatch caused the low reading, including a restart still under way after release. |
| `economic_dispatch` | An economic demand response dispatch caused it, including restart after release. |
| `site_driven` | The site's own reason caused it: maintenance, equipment fault, weather closure, production plan, or cutting load by choice without a market dispatch. |
| `unclear` | The records do not show why, or they cannot be trusted. |

Tie-breaks:

- Already down, or going to be down, for the site's own reason: `site_driven`, even if a dispatch was also issued.
- A dispatch that ended before HE9 explains a low HE9 only if the notes show the site was still restarting.
- Dispatch times are checked against the notes (time zone, data entry) before they are relied on.
- A late log entry counts only if the notes support it. Reconstructed from memory with nothing else: `unclear`.
- A dispatch that did not affect HE9 does not explain HE9.

## How `labels.json` was made

- A site-day is "low" when HE9 is under 70% of the site's typical HE9 (median of its five highest
  HE9 readings across ten peak days). That gives 40 low site-days.
- 30 were labeled by hand, reading the same rendered records the model gets. The other 10 are left
  unlabeled for plumbing checks, so the model prompt is never tried on a labeled day before the
  scored run.
- Labels were committed before the keyword baseline was written and before any model run
  (see the git history).
- **The labeler is also the author of the data and the prompt: the AI assistant that built this
  project, not a demand response specialist.** Treat the scores accordingly.

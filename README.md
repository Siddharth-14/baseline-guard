# baseline-guard

Which demand response sites get a lower PJM **Winter Peak Load** when it moves to a single hour, why
each low reading happened, and the evidence for it.

> **Synthetic data, not a registration tool, not affiliated with Voltus or PJM.** Every site, load,
> dispatch and note is invented. The tool never edits or proposes a registration value.

Live demo: https://baseline-guard.netlify.app

## The problem

Winter Peak Load (WPL) is a baseline taken from five winter peak days.

| | Through delivery year 2026/27 | From delivery year 2027/28 |
|---|---|---|
| Read from each day | the highest hour between HE7 and HE21 | HE9 only (8 to 9 a.m. Eastern) |

A site that is curtailed in that one hour reads low, and its baseline drops with it. A
[Voltus presentation to PJM's Market Implementation Committee, 7 October 2026](https://www.pjm.com/-/media/DotCom/committees-groups/committees/mic/2026/20261007/20261007-item-05-3---winter-peak-load-calculation---presentation---voltus.pdf),
says there is a high probability that demand response sites "will already be dispatched during the
hour WPL is measured".

A 35% rule lets up to two very low days be left out, and **it tests a different quantity under each
method**: the day's HE7-HE21 average under the earlier one, the day's HE9 load under the new one.
[core/RULES.md](core/RULES.md) lists what the quoted manual text leaves open and what the code does
about each point.

## What it does

- Computes WPL both ways on the same hourly load. Code does all arithmetic.
- For each low HE9 reading, gathers the dispatch log and operator notes, asks a small local model
  for a cause (`pjm_dispatch`, `economic_dispatch`, `site_driven`, `unclear`) with verbatim quotes,
  and withholds the label if any quote is not in the records.
- Writes a per-site memo from computed readings and checked quotes only.
- Shows it on a static page: the worst-affected site first, a portfolio table and the evaluation.

On the synthetic portfolio, winter 2025/26: 11 of 12 sites read at least 10% lower under HE9 and one
gets no HE9 figure (three of its days meet the exclusion test). The largest drop is Ostrebeck
Foundry, 42.22 MW to 15.85 MW (-62%). The data was built to show the effect, so these counts say
nothing about real portfolios.

## The evaluation

**The keyword rules scored higher than the model.** 30 low site-days, labeled by hand before any model run.

| | Local model + quote check | Keyword rules |
|---|---|---|
| Right label | 22/30 (95% interval 56-86%) | 24/30 (63-90%) |
| Real PJM dispatch days found | 4 of 9 | 8 of 9 |
| Other days wrongly called PJM dispatch | 0 of 21 | 2 of 21 |
| Quotes not found in the records | 1 of 47 | 0 of 24 |

- The gap is too small to call (exact McNemar p = 0.77).
- The model's zero false PJM calls is not a strength on its own: it found only 4 of the 9 real PJM
  days, usually calling the rest the site's own cause.
- One real failure: the log shows 11:00-16:00 and a note says those times are UTC. The model quoted
  two real notes, ignored that one and blamed the site. The quote check passed, because it proves a
  quote exists, not that it supports the label.
- One author wrote the data, the notes, the labels, the prompt and the rules: the AI assistant that
  built this project, not a demand response specialist. That author knew the vocabulary the rules
  look for.

Full numbers and checks: [eval/RESULTS.md](eval/RESULTS.md), [eval/VALIDATION.md](eval/VALIDATION.md),
[data/LABELING.md](data/LABELING.md), [data/VALIDATION.md](data/VALIDATION.md).

## How it runs for $0

| Piece | What is used | Cost |
|---|---|---|
| Model | [qwen2.5:7b-instruct](https://ollama.com/library/qwen2.5) (Apache-2.0) through [Ollama](https://ollama.com/pricing), on a laptop | free, no key |
| Code | Python 3.11 standard library; plain HTML, CSS and JavaScript | free |
| Hosting | static files on the [Netlify free plan](https://www.netlify.com/pricing/) | free |
| Repository | public repository on [GitHub Free](https://github.com/pricing) | free |

Pricing pages checked 5 December 2026. Netlify's free plan has a monthly credit allowance with a
hard limit: if it runs out the site pauses until the next cycle, and nothing is charged.

The model runs once, ahead of time. The page's own code reads precomputed JSON and requests nothing
but its own files: no server code, no API, no key, no analytics. On the free plan Netlify adds one
thing of its own: a "Powered by Netlify" badge script, served from the same address.

## Limits

- **Synthetic data.** Loads are cleaner than real meter data, and sites carry no zone.
- Part of every change between methods is ordinary load shape (daily peak against 9:00), 1-4% even
  at sites with no low day. It is not all curtailment.
- **Not a registration tool.** No weather adjustment, loss factor, nominated capacity or add-back.
- The rules are implemented from the manual text as quoted in the presentation, not from the manual.
- "Low" means HE9 under 70% of the site's typical HE9: a screening choice of this tool, not a PJM rule.
- Labels are often wrong (see above), and a passed quote check does not make a label right. Read the
  records.
- The 2025/26 dates are the five peak days the presentation names; the 2024/25 dates are placeholders.

## Run it

Python 3.11, no packages to install.

```bash
python3.11 -m unittest
```

```bash
python3.11 -m eval.run_eval
```

```bash
python3.11 -m scripts.build_web
```

```bash
python3.11 -m http.server 8000 --directory web
```

`python3.11 data/generate.py` rebuilds the data from its seed. To rerun the model (about 3 minutes
for 40 site-days on an Apple Silicon laptop with 18 GB):

```bash
ollama pull qwen2.5:7b-instruct
```

```bash
python3.11 -m scripts.run_agent
```

(`ollama serve` must be running.)

## Layout

| Folder | Contents |
|---|---|
| `core/` | both WPL methods and the rule notes |
| `data/` | seeded generator, synthetic JSON, hand labels |
| `agent/` | gather, classify, verify, memo; saved raw model answers |
| `eval/` | keyword baseline, scoring, results |
| `web/` | the static page and its precomputed data |
| `scripts/` | model run, web build, demo recording |
| `video/` | demo video and its captions |
| `tests/` | `unittest` checks (the page check also needs Node, the video cut check ffmpeg) |

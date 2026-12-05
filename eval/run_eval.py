"""Score the saved model answers and the keyword baseline against the 30 hand labels.

    python -m eval.run_eval     # needs no model; writes eval/results.json and eval/RESULTS.md
"""
import json
from math import comb, sqrt

from agent.pipeline import LABELS, ROOT, gather, load_data, verify
from eval import baseline


def wilson(k, n, z=1.96):
    """95% interval for a proportion; honest about how little 30 cases say."""
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, mid - half), min(1.0, mid + half)]


def mcnemar(a, b):
    """Exact two-sided p for two classifiers scored on the same cases (a, b: days only one missed)."""
    n = a + b
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n) if n else 1.0


def score(truth, results):
    """truth: {key: label}. results: {key: verify() output}."""
    n = len(truth)
    right = sum(results[k]["label"] == t for k, t in truth.items())
    raw_right = sum(results[k]["model_label"] == t for k, t in truth.items())
    not_pjm = [k for k, t in truth.items() if t != "pjm_dispatch"]
    false_pjm = sum(results[k]["label"] == "pjm_dispatch" for k in not_pjm)
    said_pjm = sum(r["label"] == "pjm_dispatch" for k, r in results.items() if k in truth)
    quotes = [q for k in truth for q in results[k]["quotes"]]
    return {
        "n": n, "correct": right, "accuracy": right / n, "accuracy_95": wilson(right, n),
        "correct_before_quote_check": raw_right,
        "false_pjm": false_pjm, "not_pjm": len(not_pjm), "false_pjm_rate": false_pjm / len(not_pjm),
        "said_pjm": said_pjm, "pjm_days": n - len(not_pjm),
        "pjm_found": sum(results[k]["label"] == t == "pjm_dispatch" for k, t in truth.items()),
        "quotes": len(quotes), "unsupported_quotes": sum(q["source"] is None for q in quotes),
        "labels_withheld": sum(bool(results[k]["problems"]) for k in truth),
        "confusion": {t: {p: sum(truth[k] == t and results[k]["label"] == p for k in truth)
                          for p in LABELS} for t in LABELS},
    }


def run(outputs_path=ROOT / "agent" / "outputs.json"):
    data = load_data()
    outputs = json.loads(outputs_path.read_text())
    traps = {(t["site_id"], t["date"]): t["trap"]
             for t in json.loads((ROOT / "data" / "traps.json").read_text())}
    labels = json.loads((ROOT / "data" / "labels.json").read_text())
    truth, model, rules, why = {}, {}, {}, {}
    for item in labels:
        key = (item["site_id"], item["date"])
        case = gather(data, *key)
        truth[key], why[key] = item["label"], item["why"]
        model[key] = verify(case, outputs["answers"]["|".join(key)])
        rules[key] = verify(case, baseline.classify(case))
    by_trap = {}
    for key, label in truth.items():
        row = by_trap.setdefault(traps[key], {"n": 0, "model": 0, "rules": 0})
        row["n"] += 1
        row["model"] += model[key]["label"] == label
        row["rules"] += rules[key]["label"] == label
    cases = [{"site_id": k[0], "date": k[1], "trap": traps[k], "truth": truth[k], "why": why[k],
              "model": model[k], "rules": rules[k]["label"]} for k in sorted(truth)]
    only_model = sum(model[k]["label"] != t and rules[k]["label"] == t for k, t in truth.items())
    only_rules = sum(rules[k]["label"] != t and model[k]["label"] == t for k, t in truth.items())
    return {"model_name": outputs["model"], "model_digest": outputs["digest"],
            "model": score(truth, model), "rules": score(truth, rules),
            "paired": {"only_model_wrong": only_model, "only_rules_wrong": only_rules,
                       "mcnemar_p": mcnemar(only_model, only_rules)},
            "by_trap": by_trap, "cases": cases}


def markdown(r):
    m, k = r["model"], r["rules"]

    def acc(s):
        lo, hi = s["accuracy_95"]
        return f"{s['correct']}/{s['n']} ({s['accuracy']:.0%}; 95% interval {lo:.0%}-{hi:.0%})"

    def pjm(s):
        return f"{s['false_pjm']}/{s['not_pjm']} ({s['false_pjm_rate']:.0%})"

    lines = [
        "# Evaluation results", "",
        f"Model: `{r['model_name']}` (digest `{r['model_digest'][:12]}`), temperature 0. "
        f"{m['n']} hand-labeled synthetic site-days.", "",
        "| Metric | Local model + quote check | Keyword rules |", "|---|---|---|",
        f"| Accuracy | {acc(m)} | {acc(k)} |",
        f"| False `pjm_dispatch` rate (days that were not) | {pjm(m)} | {pjm(k)} |",
        f"| PJM dispatch days found | {m['pjm_found']}/{m['pjm_days']} | {k['pjm_found']}/{k['pjm_days']} |",
        f"| Unsupported citations | {m['unsupported_quotes']} of {m['quotes']} quotes | "
        f"{k['unsupported_quotes']} of {k['quotes']} quotes |",
        f"| Labels withheld by the quote check | {m['labels_withheld']} | {k['labels_withheld']} |",
        f"| Accuracy before the quote check | {m['correct_before_quote_check']}/{m['n']} | "
        f"{k['correct_before_quote_check']}/{k['n']} |",
    ]
    p = r["paired"]
    lines += ["", f"Same days, paired: only the model is wrong on {p['only_model_wrong']}, only the rules "
                  f"on {p['only_rules_wrong']} (exact McNemar p = {p['mcnemar_p']:.2f}). At this size "
                  "neither is shown to be better."]
    for title, s in (("Local model", m), ("Keyword rules", k)):
        lines += ["", f"## Confusion matrix: {title.lower()}", "",
                  "Rows are the hand label, columns the answer.", "",
                  "| | " + " | ".join(f"`{p}`" for p in LABELS) + " |",
                  "|---|" + "---|" * len(LABELS)]
        lines += [f"| `{t}` | " + " | ".join(str(s["confusion"][t][p]) for p in LABELS) + " |"
                  for t in LABELS]
    lines += ["", "## By planted trap (very small counts)", "",
              "| Trap | Days | Model right | Rules right |", "|---|---|---|---|"]
    lines += [f"| {t.replace('_', ' ')} | {v['n']} | {v['model']} | {v['rules']} |"
              for t, v in sorted(r["by_trap"].items(), key=lambda kv: -kv[1]["n"])]
    lines += ["", "## Every model miss", "", "| Site | Day | Hand label | Model answer | Trap |",
              "|---|---|---|---|---|"]
    lines += [f"| {c['site_id']} | {c['date']} | `{c['truth']}` | `{c['model']['label']}` | "
              f"{c['trap'].replace('_', ' ')} |"
              for c in r["cases"] if c["model"]["label"] != c["truth"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    results = run()
    (ROOT / "eval" / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    (ROOT / "eval" / "RESULTS.md").write_text(markdown(results))
    print(markdown(results))

"""Precompute everything the static page shows into web/data/*.json. Needs no model.

    python -m scripts.build_web
"""
import json

from agent.pipeline import LABELS, ROOT, gather, load_data, low_days, memo, typical, verify
from core.wpl import he9, wpl_earlier, wpl_new

OUT = ROOT / "web" / "data"
FOCUS = "2025/26"  # the winter a DY 2027/28 registration looks back to


def read(path):
    return json.loads((ROOT / path).read_text())


def trim_quotes(case, result):
    """Drop the "N012 | time | author |" prefix from a quote; the page shows it separately.
    What remains is still word for word."""
    prefixes = {n["id"]: f"{n['id']} | {n['written_at']} | {n['author']} | " for n in case["notes"]}
    prefixes.update({e["id"]: f"{e['id']} | " for e in case["entries"]})
    for quote in result["quotes"]:
        text = quote["text"].strip(" \"'")
        quote["text"] = text.removeprefix(prefixes.get(quote["source"], "")) or text
    return result


def change(earlier, new):
    if earlier["wpl"] is None or new["wpl"] is None:
        return {"mw": None, "pct": None}
    mw = new["wpl"] - earlier["wpl"]
    return {"mw": mw, "pct": 100 * mw / earlier["wpl"]}


def build():
    data = load_data()
    outputs = read("agent/outputs.json")
    labels = {(x["site_id"], x["date"]): x for x in read("data/labels.json")}
    low = set(low_days(data))
    winters = data["meta"]["winters"]

    sites, rows = {}, []
    for site in data["sites"]:
        sid, series = site["id"], data["load"][site["id"]]
        detail = {**site, "typical_he9": typical(series, 9), "winters": {}}
        row = {**site, "winters": {}}
        wpl, findings = {}, {}
        for winter, dates in winters.items():
            days = {d: series[d] for d in dates}
            earlier, new = wpl_earlier(days), wpl_new(days)
            wpl[winter] = (earlier, new)
            shown, causes = [], {label: 0 for label in LABELS}
            for d in dates:
                day = {"date": d, "load": series[d], "he9": he9(series[d]), "low": (sid, d) in low,
                       "dispatch": [e for e in data["dispatch_log"] if (e["site_id"], e["date"]) == (sid, d)]}
                if day["low"]:
                    case = gather(data, sid, d)
                    result = trim_quotes(case, verify(case, outputs["answers"][f"{sid}|{d}"]))
                    causes[result["label"]] += 1
                    findings[d] = {"he9": day["he9"], "result": result}
                    day.update(facts=case["facts"], notes=case["notes"], result=result,
                               hand=labels.get((sid, d)))
                shown.append(day)
            summary = {"earlier": earlier, "new": new, "change": change(earlier, new)}
            detail["winters"][winter] = {**summary, "days": shown}
            row["winters"][winter] = {**summary, "causes": causes,
                                      "low_days": sum(d["low"] for d in shown)}
        detail["memo"] = memo(site["name"], wpl, findings)
        sites[sid] = detail
        rows.append(row)

    comparable = [r for r in rows if r["winters"][FOCUS]["change"]["mw"] is not None]
    worst = min(comparable, key=lambda r: r["winters"][FOCUS]["change"]["mw"])["id"]

    evaluation = read("eval/results.json")
    failure = read("eval/failure.json")
    key = (failure["site_id"], failure["date"])
    case = gather(data, *key)
    scored = next(c for c in evaluation["cases"] if (c["site_id"], c["date"]) == key)
    assert scored["model"]["label"] != scored["truth"], "eval/failure.json must name a real miss"
    assert failure["missed_record"] in case["sources"]
    evaluation["failure"] = {**failure, "site": case["site"], "facts": case["facts"],
                             "entries": case["entries"], "notes": case["notes"],
                             "truth": scored["truth"], "rules": scored["rules"],
                             "why_label": scored["why"], "result": trim_quotes(case, scored["model"])}
    evaluation["system_prompt"] = outputs["system_prompt"]

    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"focus": FOCUS, "worst": worst, "winters": winters, "model": outputs["model"],
            "low_days": len(low), "sites": len(rows)}
    for name, value in (("portfolio", {"meta": meta, "sites": rows}), ("sites", sites),
                        ("eval", evaluation)):
        (OUT / f"{name}.json").write_text(json.dumps(value, separators=(",", ":")) + "\n")
    return meta, sites


if __name__ == "__main__":
    meta, sites = build()
    worst = sites[meta["worst"]]
    summary = worst["winters"][meta["focus"]]
    print(f"worst site: {worst['name']}: earlier {summary['earlier']['wpl']:.2f} MW, "
          f"HE9 {summary['new']['wpl']:.2f} MW ({summary['change']['pct']:.0f}%)")
    print(worst["memo"])

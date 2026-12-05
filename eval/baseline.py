"""Keyword-rule baseline: the labeling guide written as word lists, no model.

Reads the same gathered records as the model and answers in the same shape, so it goes through
the same quote check. Written once, after labeling and before the first model run. The word lists
are generic, but their author also wrote the notes, which favours this baseline.
"""
import json
import re

from agent.pipeline import covers_he9

DOUBT = r"not sure|unsure|unconfirmed|from memory|guess"
OWN_REASON = (r"maintenance|planned|scheduled|inspection|outage|shut ?down|closed|fail|fault|trip"
              r"|repair|holiday|training|frozen|inventory|on our own")
RESTART = r"released|ended|restart|ramp|start-?up"
TYPE_LABEL = {"load management": "pjm_dispatch", "economic": "economic_dispatch"}


def _first(pattern, notes):
    return next((n["text"] for n in notes if re.search(rf"\b(?:{pattern})", n["text"], re.I)), None)


def _shift(clock, hours):
    return f"{max(int(clock[:2]) + hours, 0):02}{clock[2:]}"


def classify(case):
    notes, entries = case["notes"], case["entries"]
    if _first("utc", notes):  # re-read the log as UTC (Eastern is UTC-5 in winter)
        entries = [{**e, "start": _shift(e["start"], -5), "end": _shift(e["end"], -5)} for e in entries]

    def answer(label, quote=None):
        return json.dumps({"label": label, "quotes": [quote] if quote else [], "reason": "keyword rule"})

    if (hit := _first(DOUBT, notes)):
        return answer("unclear", hit)
    if (hit := _first(OWN_REASON, notes)):
        return answer("site_driven", hit)
    for e in entries:
        restarting = e["end"] <= "08:00" and _first(RESTART, notes)
        if covers_he9(e) or restarting:
            return answer(TYPE_LABEL[e["type"]], case["sources"][e["id"]])
    return answer("unclear")

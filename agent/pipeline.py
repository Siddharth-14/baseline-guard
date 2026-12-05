"""The agent in three plain steps: gather -> classify -> verify, then a memo from verified fields.

The model only reads, picks a label and quotes. Every number is worked out here or in core/wpl.py.
"""
import json
import re
import urllib.request
from datetime import date
from pathlib import Path
from statistics import median

from core.wpl import he9

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen2.5:7b-instruct"  # Apache-2.0, runs locally through Ollama
OLLAMA = "http://127.0.0.1:11434"
OPTIONS = {"temperature": 0, "seed": 7, "num_ctx": 8192, "num_predict": 400}
LABELS = ("pjm_dispatch", "economic_dispatch", "site_driven", "unclear")
LOW_SHARE = 0.70   # a screening threshold of this tool, not a PJM rule
MIN_QUOTE = 8      # characters; shorter "quotes" prove nothing


def load_data(folder=ROOT / "data"):
    return {name: json.loads((folder / f"{name}.json").read_text())
            for name in ("meta", "sites", "load", "dispatch_log", "notes")}


# --- screening -------------------------------------------------------------

def typical(days, he):
    """Median of a site's five highest readings for that hour, so low days cannot drag it down."""
    return median(sorted((hours[he - 1] for hours in days.values()), reverse=True)[:5])


def low_days(data):
    """(site_id, date) pairs whose HE9 load is under LOW_SHARE of the site's typical HE9."""
    found = []
    for site_id, days in data["load"].items():
        cut = LOW_SHARE * typical(days, 9)
        found += [(site_id, d) for d, hours in sorted(days.items()) if he9(hours) < cut]
    return found


# --- step 1: gather --------------------------------------------------------

def _names_day(text, day):
    suffix = "th" if 11 <= day.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day.day % 10, "th")
    return re.search(rf"\b{day:%b}[a-z]* {day.day}\b|\b{day.day}{suffix}\b", text) is not None


def notes_for(data, site_id, day_str):
    """Notes written that day or the day before, notes within three weeks that name the date,
    and next-day notes that say "yesterday"."""
    day = date.fromisoformat(day_str)
    picked = []
    for note in data["notes"]:
        if note["site_id"] != site_id:
            continue
        gap = (date.fromisoformat(note["written_at"][:10]) - day).days
        if (gap in (-1, 0)
                or (abs(gap) <= 21 and _names_day(note["text"], day))
                or (gap == 1 and "yesterday" in note["text"].lower())):
            picked.append(note)
    return sorted(picked, key=lambda n: n["written_at"])


def covers_he9(entry):
    return entry["start"] < "09:00" and entry["end"] > "08:00"


def _hour_ranges(hours):
    runs = []
    for he in hours:
        if runs and he == runs[-1][1] + 1:
            runs[-1][1] = he
        else:
            runs.append([he, he])
    return ", ".join(f"HE{a}" if a == b else f"HE{a}-HE{b}" for a, b in runs) or "no hour"


def gather(data, site_id, day):
    site = next(s for s in data["sites"] if s["id"] == site_id)
    days = data["load"][site_id]
    usual = typical(days, 9)
    entries = [e for e in data["dispatch_log"] if e["site_id"] == site_id and e["date"] == day]
    notes = notes_for(data, site_id, day)
    low_hours = [he for he in range(1, 25) if days[day][he - 1] < LOW_SHARE * typical(days, he)]

    facts = [f"HE9 load was {he9(days[day]):.2f} MW, {100 * he9(days[day]) / usual:.0f}% of this "
             f"site's typical HE9 ({usual:.2f} MW).",
             f"Load was under {LOW_SHARE:.0%} of typical in: {_hour_ranges(low_hours)}."]
    for e in entries:
        fact = f"{e['id']} as entered {'covers' if covers_he9(e) else 'does not cover'} HE9."
        if e["end"] <= "08:00":
            fact += " It ended before HE9 began."
        late = (date.fromisoformat(e["logged_at"][:10]) - date.fromisoformat(day)).days
        if late > 0:
            fact += f" It was logged {late} days after the operating day."
        facts.append(fact)
    if not entries:
        facts.append("There is no dispatch log entry for this day.")

    dispatch = {e["id"]: f"{e['id']} | {e['type']} | start {e['start']} | end {e['end']} | "
                         f"logged {e['logged_at']}" for e in entries}
    written = {n["id"]: f"{n['id']} | {n['written_at']} | {n['author']} | {n['text']}" for n in notes}
    return {"site_id": site_id, "site": site["name"], "kind": site["kind"], "date": day,
            "facts": facts, "entries": entries, "notes": notes,
            "sources": {**dispatch, **written},  # the only text a quote may come from
            "dispatch_lines": list(dispatch.values()), "note_lines": list(written.values())}


def render(case):
    day = date.fromisoformat(case["date"])
    return "\n".join([
        f"SITE: {case['site']} ({case['kind']})",
        f"OPERATING DAY: {case['date']} ({day:%A}). Eastern time. HE9 is 08:00-09:00.",
        "", "FACTS (worked out by code; do not quote these):",
        *(f"- {f}" for f in case["facts"]),
        "", "DISPATCH LOG (entries for this day):",
        *(case["dispatch_lines"] or ["(none)"]),
        "", "OPERATOR NOTES:",
        *(case["note_lines"] or ["(none)"]),
    ])


# --- step 2: classify ------------------------------------------------------

SYSTEM = """You review why a demand response site's load was low in hour ending 9 (HE9, 08:00-09:00 Eastern) on a PJM winter peak day.

Pick exactly one label:
pjm_dispatch: a PJM load management dispatch caused the low reading.
economic_dispatch: an economic demand response dispatch caused the low reading.
site_driven: the site's own reason caused it (maintenance, equipment fault, weather closure, production plan, or cutting load by choice without a market dispatch).
unclear: the records do not show why, or they cannot be trusted.

How to judge:
- If the site was already down, or going to be down, for its own reason, it is site_driven even when a dispatch was also issued.
- A dispatch that ended just before HE9 still explains a low HE9 if the notes show the site was still restarting.
- Check the notes for time zone or data entry problems before relying on dispatch times.
- A log entry made days later is reliable only if the notes support it.
- A dispatch that did not affect HE9 does not explain HE9.

Do not calculate anything. Use the FACTS as given.
Evidence: copy up to three short passages word for word from DISPATCH LOG or OPERATOR NOTES. Never quote FACTS and never rephrase inside a quote. List only real passages, never placeholders such as "n/a". Every label except unclear needs at least one quote.

Answer in JSON: quotes, then a reason of at most 30 words, then label."""

SCHEMA = {
    "type": "object",
    "properties": {
        "quotes": {"type": "array", "items": {"type": "string"}},
        "reason": {"type": "string"},
        "label": {"type": "string", "enum": list(LABELS)},
    },
    "required": ["quotes", "reason", "label"],
}


def ollama(path, body=None, timeout=300):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # local only, no proxy
    request = urllib.request.Request(OLLAMA + path, body and json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


def classify(case, model=MODEL):
    """Raw model answer as text. Parsing and checking happen in verify()."""
    reply = ollama("/api/chat", {
        "model": model, "stream": False, "format": SCHEMA, "options": OPTIONS,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": render(case)}],
    })
    return reply["message"]["content"]


# --- step 3: verify --------------------------------------------------------

def _squash(text):
    return " ".join(text.translate(str.maketrans("‘’“”", "''\"\"")).split())


def find_quote(quote, sources):
    """ID of the record that contains the quote word for word, else None."""
    needle = _squash(quote).strip(" \"'")
    if len(needle) < MIN_QUOTE:
        return None
    return next((sid for sid, line in sources.items() if needle in _squash(line)), None)


def verify(case, raw):
    """Check every quote against the gathered records. Anything unsupported becomes 'unclear'."""
    try:
        answer = json.loads(raw)
        said, reason = answer["label"], str(answer.get("reason", ""))
        quotes = [{"text": str(q), "source": find_quote(str(q), case["sources"])}
                  for q in answer.get("quotes", []) if str(q).strip()]
    except (ValueError, KeyError, TypeError, AttributeError):
        said, reason, quotes = None, "", []
    problems = []
    if said not in LABELS:
        problems.append("the answer could not be read")
    if any(q["source"] is None for q in quotes):
        problems.append("a quote is not in the records")
    if said in LABELS and said != "unclear" and not quotes:
        problems.append("no quote was given")
    return {"model_label": said, "label": "unclear" if problems else said,
            "reason": reason, "quotes": quotes, "problems": problems}


# --- memo ------------------------------------------------------------------

PHRASES = {
    "pjm_dispatch": "attributed to a PJM load management dispatch",
    "economic_dispatch": "attributed to an economic dispatch",
    "site_driven": "attributed to the site's own operations",
    "unclear": "cause unclear",
}


def nice(day):
    parsed = date.fromisoformat(day)
    return f"{parsed:%b} {parsed.day}, {parsed.year}"


def _method_line(name, result):
    if result["wpl"] is None:
        why = ", ".join(nice(d) for d in result["eligible"])
        return (f"{name}: no figure. {len(result['eligible'])} days meet the 35% test ({why}); "
                "Manual 18 points to other data, subject to PJM verification.")
    dropped = ", ".join(nice(d) for d in result["excluded"]) or "none"
    return f"{name}: {result['wpl']:.2f} MW (days excluded under the 35% test: {dropped})."


def memo(site_name, winters, findings):
    """winters: {label: (earlier, new)}. findings: {date: {"he9": MW, "result": verify()}}.

    Built only from computed readings, final labels and quotes that passed the check.
    The model's free-text reason is left out on purpose.
    """
    lines = [f"{site_name}: winter peak load readings"]
    for winter, (earlier, new) in sorted(winters.items(), reverse=True):
        lines += ["", f"Winter {winter}", _method_line("Earlier method (daily HE7-21 peak)", earlier),
                  _method_line("HE9 method", new)]
        if earlier["wpl"] and new["wpl"] is not None:
            change = new["wpl"] - earlier["wpl"]
            lines.append(f"Same load, change of method: {change:+.2f} MW "
                         f"({100 * change / earlier['wpl']:+.0f}%).")
    lines += ["", "Low HE9 readings"]
    if not findings:
        lines.append("None.")
    open_days = []
    for day, item in sorted(findings.items(), reverse=True):
        result = item["result"]
        lines.append(f"{nice(day)}: {item['he9']:.2f} MW, {PHRASES[result['label']]}.")
        if result["label"] == "unclear":
            open_days.append(nice(day))
        if result["problems"]:
            lines.append(f"  Label withheld because {' and '.join(result['problems'])}.")
        else:
            lines += [f"  “{q['text']}” ({q['source']})" for q in result["quotes"]]
    if open_days:
        lines += ["", f"Needs a person: {', '.join(open_days)}."]
    lines += ["", "Labels come from a small local model; quotes are checked against the records, "
                  "labels are not. This memo does not edit or propose a registration value."]
    return "\n".join(lines)

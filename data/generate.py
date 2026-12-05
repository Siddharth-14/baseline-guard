"""Seeded synthetic data for baseline-guard. Every site, load, dispatch and note is invented.

    python data/generate.py     # rewrites meta, sites, load, dispatch_log, notes, traps (.json)

Hours are Eastern, hour-ending. data/labels.json is written by hand and never touched here.
"""
import json
import random
from pathlib import Path

SEED = 20261205
HERE = Path(__file__).resolve().parent

WINTERS = {
    # Placeholder dates, not PJM's list.
    "2024/25": ["2024-12-12", "2025-01-07", "2025-01-15", "2025-01-23", "2025-02-18"],
    # The five days the source deck names for winter 2025/26. Only the dates are real.
    "2025/26": ["2026-01-27", "2026-01-28", "2026-01-29", "2026-01-30", "2026-02-09"],
}

# Share of nominal load, HE1..HE24.
SHAPES = {
    "flat": [.97] * 6 + [.99] * 3 + [1.0] * 11 + [.98] * 4,
    "cold": [.86, .86, .72, .86, .88, .90, .93, .96, .97, .99, 1.0, 1.0,
             .99, .98, .80, .97, .98, .97, .95, .93, .92, .90, .88, .87],
    "dairy": [.55, .58, .70, .95, .98, 1.0, 1.0, .99, 1.0, .99, .98, .96,
              .88, .84, .82, .80, .80, .78, .74, .70, .66, .62, .58, .55],
    "two_shift": [.58] * 4 + [.78, .84, .96, .98, .99, 1.0, 1.0, .97, .98,
                              1.0, .99, .98, .97, .96, .95, .94, .93, .92, .66, .62],
    "foundry": [.45, .45, .46, .48, .70, .85, .95, .98, .99, 1.0, .99, .96,
                .99, 1.0, .99, .97, .88, .84, .82, .80, .74, .55, .50, .47],
    "day_shift": [.24, .24, .24, .25, .28, .48, .82, .94, .97, 1.0, 1.0, .92,
                  .98, 1.0, .99, .96, .85, .60, .34, .30, .28, .26, .25, .24],
    "cement": [1.0, 1.0, 1.0, 1.0, 1.0, .99, .95, .93, .93, .92, .92, .91,
               .92, .92, .92, .92, .91, .90, .90, .91, .93, .98, 1.0, 1.0],
}

SITES = [  # id, name, kind, nominal MW, shape
    ("S01", "Ostrebeck Foundry", "iron foundry", 42.0, "foundry"),
    ("S02", "Quillhaven Paperboard", "paperboard mill", 65.0, "flat"),
    ("S03", "Vellmar Cold Storage", "refrigerated warehouse", 8.5, "cold"),
    ("S04", "Brindlemoor Dairy", "dairy processor", 6.2, "dairy"),
    ("S05", "Corvane Plastics", "injection molding plant", 12.0, "two_shift"),
    ("S06", "Halcyrn Data Annex", "data center", 19.0, "flat"),
    ("S07", "Peverel Glassworks", "glass container plant", 27.0, "flat"),
    ("S08", "Mossgate Lumber", "sawmill", 4.8, "day_shift"),
    ("S09", "Skerrow Steel Service", "steel service center", 15.0, "day_shift"),
    ("S10", "Wyndlow Cement", "cement grinding plant", 33.0, "cement"),
    ("S11", "Falkmere Packaging", "corrugated box plant", 3.9, "day_shift"),
    ("S12", "Tamsin Ridge Aggregates", "stone quarry", 7.2, "day_shift"),
]

LM, ECON = "load management", "economic"


def event(site, day, trap, load, dispatch=(), notes=()):
    """load: (first HE, last HE, share of normal). dispatch: (type, start, end, logged at)."""
    return dict(site=site, day=day, trap=trap, load=load, dispatch=dispatch, notes=notes)


# One entry per low site-day.
EVENTS = [
    # Ostrebeck Foundry
    event("S01", "2026-01-27", "plain", [(7, 11, .15)],
          [(LM, "06:00", "11:00", "2026-01-27 05:41")],
          [("2026-01-27 05:44", "shift lead", "PJM load management call for our zone, 6 to 11. Holding both induction furnaces and sending the melt crew to the pattern shop.")]),
    event("S01", "2026-01-28", "late_log", [(7, 11, .15)],
          [(LM, "06:00", "11:00", "2026-02-03 14:20")],
          [("2026-01-28 05:58", "shift lead", "Second PJM call in two days, same window as yesterday. Furnaces go to hold at 6."),
           ("2026-02-03 14:22", "ops coordinator", "Backfilled the Jan 28 curtailment in the dispatch log. I missed entering it that week.")]),
    event("S01", "2026-01-29", "ramp_back", [(6, 8, .15), (9, 9, .45), (10, 10, .70), (11, 11, .90)],
          [(LM, "05:00", "08:00", "2026-01-29 04:32")],
          [("2026-01-29 08:05", "shift lead", "Released at 8. Furnaces went cold during the three hours on hold, first tap will not be before 9:30.")]),
    event("S01", "2026-01-30", "timezone", [(7, 11, .15)],
          [(LM, "11:00", "16:00", "2026-01-30 05:50")],
          [("2026-01-30 06:02", "shift lead", "Another PJM call this morning, furnaces down from 6."),
           ("2026-01-30 09:15", "energy coordinator", "Heads up: I typed today's times straight off the aggregator portal and the portal runs on UTC. The real window is 6 to 11 our time.")]),
    # Quillhaven Paperboard
    event("S02", "2026-01-27", "shutdown_during_dispatch", [(5, 24, .52)],
          [(LM, "07:00", "12:00", "2026-01-27 06:15")],
          [("2026-01-13 10:05", "planner", "PM2 felt change is booked for Tue Jan 27, 04:00 start, about 20 hours."),
           ("2026-01-27 06:25", "control room", "PJM notice came in at 06:15. PM2 has been down since 4 for the felt change, nothing more we can usefully shed on PM1.")]),
    event("S02", "2026-01-28", "plain", [(7, 10, .40)],
          [(LM, "06:00", "10:00", "2026-01-28 05:48")],
          [("2026-01-28 06:05", "control room", "PJM load management event 6 to 10. Both refiners and the PM1 stock prep are off.")]),
    event("S02", "2026-02-09", "plain", [(7, 10, .50)],
          [(ECON, "06:00", "10:00", "2026-02-09 05:35")],
          [("2026-02-08 16:40", "energy desk", "Offered 30 MW into the PJM economic market for tomorrow morning."),
           ("2026-02-09 06:00", "control room", "Economic offer cleared, 6 to 10. Refiners down.")]),
    # Vellmar Cold Storage
    event("S03", "2026-01-27", "plain", [(7, 10, .35)],
          [(ECON, "06:00", "10:00", "2026-01-27 05:30")],
          [("2026-01-27 06:02", "night lead", "Market dispatch started at 6. Compressors off until 10, rooms were pre-cooled overnight.")]),
    event("S03", "2026-01-28", "ramp_back", [(6, 8, .30), (9, 9, .55), (10, 10, .80)],
          [(ECON, "05:00", "08:00", "2026-01-28 04:40")],
          [("2026-01-28 08:10", "night lead", "Event ended at 8. Bringing compressors back one at a time to avoid a demand spike, full load maybe around 10.")]),
    event("S03", "2026-01-30", "no_explanation", [(8, 10, .45)],
          notes=[("2026-01-30 11:30", "maintenance", "Swapped the forklift charger in bay 3.")]),
    event("S03", "2026-02-09", "plain", [(8, 13, .40)],
          notes=[("2026-02-09 07:50", "refrigeration tech", "Ammonia compressor 2 tripped on high discharge temp around 7. Running on one machine and shedding defrost.")]),
    # Brindlemoor Dairy
    event("S04", "2026-01-28", "plain", [(8, 12, .40)],
          notes=[("2026-01-28 07:40", "QA", "Pasteurizer 1 failed its holding tube check. Line is stopped until the part arrives.")]),
    event("S04", "2026-01-29", "plain", [(8, 11, .35)],
          [(LM, "07:00", "11:00", "2026-01-29 06:20")],
          [("2026-01-29 07:05", "plant manager", "PJM emergency load call, 7 to 11. Fillers and CIP paused, raw silos on chill only.")]),
    event("S04", "2026-02-09", "advisory_only", [(7, 10, .45)],
          notes=[("2026-02-08 18:00", "plant manager", "PJM sent a winter storm advisory for tomorrow. No call for us."),
                 ("2026-02-09 08:20", "receiving", "Milk tankers stuck behind the plows, no raw milk before 10. Separator is idle.")]),
    # Corvane Plastics
    event("S05", "2025-01-07", "plain", [(7, 10, .35)],
          [(LM, "06:00", "10:00", "2025-01-07 05:52")],
          [("2025-01-07 06:04", "supervisor", "PJM load management event. Shed presses 3 through 14 until 10.")]),
    event("S05", "2026-01-27", "late_log", [(8, 11, .40)],
          [(LM, "07:00", "11:00", "2026-02-12 09:30")],
          [("2026-02-12 09:31", "admin", "Added a Jan 27 load management event to the log from memory while closing the month. Could not find the call email, so the times are my best guess.")]),
    event("S05", "2026-01-30", "plain", [(8, 11, .45)],
          [(ECON, "07:00", "11:00", "2026-01-30 06:45")],
          [("2026-01-30 07:03", "supervisor", "Economic DR dispatch. Holding barrel heaters on 8 of 14 presses until 11.")]),
    event("S05", "2026-02-09", "plain", [(7, 11, .50)],
          notes=[("2026-02-09 06:50", "supervisor", "Double mold change on the two big presses this morning, customer pulled that order forward.")]),
    # Halcyrn Data Annex
    event("S06", "2026-01-28", "plain", [(8, 10, .25)],
          [(ECON, "07:00", "10:00", "2026-01-28 06:40")],
          [("2026-01-28 06:55", "NOC", "Economic dispatch accepted. Moving halls A and B to on-site generation 7 to 10.")]),
    event("S06", "2026-01-29", "plain", [(8, 12, .30)],
          notes=[("2026-01-22 09:00", "facilities", "UPS-B annual maintenance is set for Thu the 29th. Hall B runs on generators 07:00 to 12:00."),
                 ("2026-01-29 07:02", "NOC", "Hall B on generator for the UPS work, as scheduled.")]),
    event("S06", "2026-02-09", "no_explanation", [(9, 9, .50)],
          notes=[("2026-02-09 14:00", "NOC", "BMS trend log has a gap this morning, ticket opened with the vendor.")]),
    # Peverel Glassworks
    event("S07", "2025-01-23", "timezone", [(9, 11, .55)],
          [(ECON, "13:00", "16:00", "2025-01-23 08:10")],
          [("2025-01-23 08:12", "energy analyst", "Cleared in the economic market this morning, pulling finishing load now."),
           ("2025-01-24 09:00", "energy analyst", "FYI the market portal export is in UTC. The 13:00 start on yesterday's log line is 8am plant time.")]),
    event("S07", "2026-01-27", "plain", [(7, 11, .55)],
          [(LM, "06:00", "11:00", "2026-01-27 05:55")],
          [("2026-01-27 06:08", "hot end lead", "PJM call. Furnace stays at hold temperature, cold end finishing and spare compressors off until 11.")]),
    event("S07", "2026-02-09", "plain", [(7, 14, .60)],
          notes=[("2026-02-09 06:20", "maintenance", "Main drive bearing on forming line B seized overnight. Line B is out until the spare is fitted.")]),
    # Mossgate Lumber
    event("S08", "2024-12-12", "plain", [(7, 9, .45)],
          notes=[("2024-12-12 07:15", "yard boss", "Late start today, debarker crew is in safety training until 9.")]),
    event("S08", "2026-01-29", "plain", [(1, 24, .08)],
          notes=[("2026-01-28 16:30", "owner", "Ice storm forecast. Mill is closed Thursday and Friday, kilns on pilot only.")]),
    event("S08", "2026-01-30", "shutdown_during_dispatch", [(1, 24, .08)],
          [(LM, "06:00", "11:00", "2026-01-30 06:10")],
          [("2026-01-30 06:20", "owner", "Got the PJM text at 6. Nobody on site anyway, we are still iced in.")]),
    event("S08", "2026-02-09", "no_explanation", [(7, 10, .10)]),
    # Skerrow Steel Service
    event("S09", "2026-01-27", "plain", [(7, 11, .20)],
          [(LM, "06:00", "11:00", "2026-01-27 05:46")],
          [("2026-01-27 06:01", "supervisor", "Load management event from PJM. Slitter and both cranes off, office heat only until 11.")]),
    event("S09", "2026-01-28", "ramp_back", [(6, 8, .20), (9, 9, .50), (10, 10, .85)],
          [(LM, "05:00", "08:00", "2026-01-28 04:30")],
          [("2026-01-28 08:30", "supervisor", "PJM released us at 8. Crew had gone to breakfast, slitter will not be threaded until almost 9:30.")]),
    event("S09", "2026-01-29", "dispatch_other_hours", [(7, 10, .40), (15, 18, .25)],
          [(LM, "14:00", "18:00", "2026-01-29 13:05")],
          [("2026-01-29 07:10", "supervisor", "Annual crane inspection this morning. Coil handling stopped until the inspector signs off."),
           ("2026-01-29 13:40", "supervisor", "PJM afternoon event, 2 to 6. Shutting the slitter.")]),
    # Wyndlow Cement
    event("S10", "2025-02-18", "plain", [(8, 10, .35)],
          [(ECON, "07:00", "10:00", "2025-02-18 06:30")],
          [("2025-02-18 07:00", "control", "Economic event cleared, mill 2 off from 7 to 10.")]),
    event("S10", "2026-01-27", "plain", [(7, 12, .25)],
          [(ECON, "06:00", "12:00", "2026-01-27 05:20")],
          [("2026-01-27 05:55", "control", "Economic dispatch 6 to noon. Both mills off, silos cover shipments.")]),
    event("S10", "2026-01-28", "voluntary_price", [(7, 11, .50)],
          notes=[("2026-01-28 06:30", "plant manager", "Real-time prices were brutal so we idled mill 2 on our own. Did not offer it into the market.")]),
    event("S10", "2026-01-30", "shutdown_during_dispatch", [(1, 24, .52)],
          [(ECON, "07:00", "10:00", "2026-01-30 05:10")],
          [("2026-01-29 17:00", "maintenance", "Mill 1 liners cracked. Down for replacement through Friday."),
           ("2026-01-30 06:40", "control", "Withdrew this morning's economic offer, nothing to give with mill 1 already down.")]),
    # Falkmere Packaging
    event("S11", "2026-01-27", "plain", [(7, 12, .35)],
          notes=[("2026-01-26 15:00", "office", "Full physical inventory tomorrow morning. Corrugator stays off until the count is done.")]),
    event("S11", "2026-01-29", "conflicting_record", [(8, 10, .40)],
          [(ECON, "07:00", "10:00", "2026-01-29 12:15")],
          [("2026-01-29 12:20", "office", "Not sure we actually got dispatched this morning. Lights flickered, the line stopped, and I never saw a confirmation from the market.")]),
    # Tamsin Ridge Aggregates
    event("S12", "2026-01-28", "plain", [(7, 12, .25)],
          notes=[("2026-01-28 07:30", "foreman", "Crusher feed is frozen solid. Thawing the hopper before we can start.")]),
    event("S12", "2026-01-30", "no_explanation", [(9, 10, .45)],
          notes=[("2026-01-30 15:00", "office", "Signed for the fuel delivery.")]),
    event("S12", "2026-02-09", "late_log", [(8, 11, .15)],
          [(LM, "07:00", "11:00", "2026-02-16 10:00")],
          [("2026-02-09 07:04", "foreman", "PJM load call. Shutting the primary crusher and screens until 11."),
           ("2026-02-16 10:02", "office", "Entered the Feb 9 PJM event today, the aggregator statement just arrived.")]),
]

# Notes on ordinary days, so that "there is a note" means nothing by itself.
OTHER_NOTES = [
    ("S01", "2025-01-07 10:00", "maintenance", "Greased the slag pot crane, no issues."),
    ("S02", "2026-01-29 05:30", "control room", "PJM cold weather advisory posted. No call for the mill so far."),
    ("S03", "2025-01-07 13:00", "maintenance", "Replaced the seal on dock door 4."),
    ("S04", "2026-01-27 09:00", "plant manager", "Cold snap, boiler running hard. Production normal."),
    ("S05", "2026-01-28 10:15", "shipping", "Resin delivery arrived on time."),
    ("S06", "2026-01-30 08:00", "facilities", "Monthly generator exercise moved to next week."),
    ("S07", "2025-02-18 14:00", "safety", "Quarterly fire pump test done."),
    ("S08", "2025-01-23 07:00", "yard boss", "PJM test message on the yard phone, no action needed."),
    ("S09", "2026-01-30 09:30", "shipping", "Coil truck running late, no effect on the line."),
    ("S10", "2026-02-09 06:15", "energy desk", "Sitting out the market today, both mills running."),
    ("S11", "2026-02-09 11:00", "office", "Office heater fixed."),
    ("S12", "2025-01-23 12:00", "foreman", "Blasting scheduled for next week."),
]


def day_load(site_id, nominal, shape, day):
    rng = random.Random(f"{SEED}:{site_id}:{day}")  # per site-day, so editing one leaves the rest alone
    level = 1 + rng.gauss(0, .015)
    hours = [nominal * share * level * (1 + rng.gauss(0, .012)) for share in SHAPES[shape]]
    for e in EVENTS:
        if (e["site"], e["day"]) == (site_id, day):
            for first, last, share in e["load"]:
                for he in range(first, last + 1):
                    hours[he - 1] *= share
    return [round(h, 2) for h in hours]


def build():
    days = [d for winter in WINTERS.values() for d in winter]
    dispatch = sorted(
        ((e["day"], e["site"], *entry) for e in EVENTS for entry in e["dispatch"]))
    notes = sorted(
        [(written, e["site"], author, text) for e in EVENTS for written, author, text in e["notes"]]
        + [(written, site, author, text) for site, written, author, text in OTHER_NOTES])
    return {
        "meta": {"seed": SEED, "synthetic": True, "winters": WINTERS,
                 "units": "MW", "hours": "Eastern Prevailing Time, hour-ending"},
        "sites": [{"id": i, "name": name, "kind": kind} for i, name, kind, _, _ in SITES],
        "load": {i: {d: day_load(i, mw, shape, d) for d in days} for i, _, _, mw, shape in SITES},
        "dispatch_log": [
            {"id": f"D{n:03}", "site_id": site, "date": day, "type": kind,
             "start": start, "end": end, "logged_at": logged}
            for n, (day, site, kind, start, end, logged) in enumerate(dispatch, 1)],
        "notes": [
            {"id": f"N{n:03}", "site_id": site, "written_at": written, "author": author, "text": text}
            for n, (written, site, author, text) in enumerate(notes, 1)],
        # What each low day was planted to test. The agent never reads this.
        "traps": [{"site_id": e["site"], "date": e["day"], "trap": e["trap"]} for e in EVENTS],
    }


def dumps(name, value):
    if name == "load":  # one line per site-day
        sites = ",\n".join(
            f' "{site}": {{\n' + ",\n".join(f'  "{d}": {json.dumps(h)}' for d, h in days.items()) + "\n }"
            for site, days in value.items())
        return "{\n" + sites + "\n}\n"
    return json.dumps(value, indent=1) + "\n"


if __name__ == "__main__":
    for name, value in build().items():
        (HERE / f"{name}.json").write_text(dumps(name, value))
    print("wrote synthetic data to", HERE)

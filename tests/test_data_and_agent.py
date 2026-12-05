import json
import unittest
from pathlib import Path

from agent.pipeline import gather, load_data, low_days, memo, verify
from core.wpl import wpl_earlier, wpl_new
from data import generate

DATA = Path(__file__).resolve().parents[1] / "data"


class SyntheticData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()

    def test_committed_files_are_what_the_seed_produces(self):
        for name, value in generate.build().items():
            self.assertEqual((DATA / f"{name}.json").read_text(), generate.dumps(name, value), name)

    def test_shape(self):
        days = {d for winter in self.data["meta"]["winters"].values() for d in winter}
        self.assertEqual(len(self.data["sites"]), 12)
        self.assertEqual(len(days), 10)
        for series in self.data["load"].values():
            self.assertEqual(set(series), days)
            self.assertTrue(all(len(h) == 24 and min(h) >= 0 for h in series.values()))

    def test_screen_flags_exactly_the_planted_days(self):
        planted = {(e["site"], e["day"]) for e in generate.EVENTS}
        self.assertEqual(set(low_days(self.data)), planted)

    def test_both_methods_run_for_every_site_and_winter(self):
        for series in self.data["load"].values():
            for winter in self.data["meta"]["winters"].values():
                days = {d: series[d] for d in winter}
                wpl_earlier(days), wpl_new(days)

    def test_planted_labels_never_reach_the_model(self):
        case = gather(self.data, "S02", "2026-01-27")
        self.assertNotIn("shutdown_during_dispatch", json.dumps(case))


class Verification(unittest.TestCase):
    case = {"sources": {"N001": "N001 | 2026-01-27 05:44 | shift lead | PJM load management call for our zone."}}

    def answer(self, label, *quotes):
        return json.dumps({"label": label, "reason": "r", "quotes": list(quotes)})

    def test_verbatim_quote_is_kept(self):
        out = verify(self.case, self.answer("pjm_dispatch", "PJM load management call"))
        self.assertEqual((out["label"], out["quotes"][0]["source"], out["problems"]), ("pjm_dispatch", "N001", []))

    def test_reworded_quote_voids_the_label(self):
        out = verify(self.case, self.answer("pjm_dispatch", "PJM load management call", "PJM called for load management"))
        self.assertEqual((out["label"], out["model_label"]), ("unclear", "pjm_dispatch"))

    def test_label_without_a_quote_or_with_a_scrap_is_void(self):
        for quotes in ((), ("PJM",)):
            self.assertEqual(verify(self.case, self.answer("site_driven", *quotes))["label"], "unclear")

    def test_unclear_needs_no_quote_and_garbage_is_unclear(self):
        self.assertEqual(verify(self.case, self.answer("unclear"))["problems"], [])
        for raw in ("not json", "[]", '{"label": "maybe", "quotes": []}', '{"quotes": []}'):
            self.assertEqual(verify(self.case, raw)["label"], "unclear")

    def test_memo_drops_unverified_quotes_and_model_reasons(self):
        bad = verify(self.case, json.dumps({"label": "pjm_dispatch", "reason": "SECRET REASON",
                                             "quotes": ["INVENTED QUOTE HERE"]}))
        days = {d: [1.0] * 24 for d in ("2026-01-27", "2026-01-28", "2026-01-29", "2026-01-30", "2026-02-09")}
        text = memo("X", {"2025/26": (wpl_earlier(days), wpl_new(days))},
                    {"2026-01-27": {"he9": 0.5, "result": bad}})
        self.assertNotIn("INVENTED QUOTE", text)
        self.assertNotIn("SECRET REASON", text)
        self.assertIn("cause unclear", text)


if __name__ == "__main__":
    unittest.main()

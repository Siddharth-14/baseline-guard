import unittest

from core.wpl import wpl_earlier, wpl_new


def flat(level, **hours):
    """24 hours at `level`, with overrides such as he9=1.0."""
    day = [level] * 24
    for key, value in hours.items():
        day[int(key[2:]) - 1] = value
    return day


def week(*days):
    return {f"d{i}": d for i, d in enumerate(days, 1)}


class DeckExample(unittest.TestCase):
    def test_illustrative_example_gives_233(self):
        # Daily HE7-21 peaks from the deck's "Current WPL Methodology" slide (MW).
        days = week(*(flat(200, he13=peak) for peak in (220, 245, 232, 250, 218)))
        result = wpl_earlier(days)
        self.assertEqual(result["wpl"], 233)
        self.assertEqual(result["excluded"], [])


class Methods(unittest.TestCase):
    def test_earlier_uses_only_he7_to_he21(self):
        inside = week(*(flat(10, he7=20) for _ in range(5)))
        also_inside = week(*(flat(10, he21=20) for _ in range(5)))
        outside = week(*(flat(10, he6=99, he22=99) for _ in range(5)))
        self.assertEqual(wpl_earlier(inside)["wpl"], 20)
        self.assertEqual(wpl_earlier(also_inside)["wpl"], 20)
        self.assertEqual(wpl_earlier(outside)["wpl"], 10)

    def test_new_is_the_mean_of_he9(self):
        days = week(*(flat(50, he9=v, he8=99, he10=99) for v in (20, 25, 30, 35, 40)))
        self.assertEqual(wpl_new(days)["wpl"], 30)


class ExclusionRule(unittest.TestCase):
    def test_earlier_tests_the_window_average_and_drops_that_days_peak(self):
        # Low all day apart from one spike: the average fails the test, so the spike goes too.
        low = flat(10, he13=95)
        result = wpl_earlier(week(flat(100), flat(100), flat(100), flat(100), low))
        self.assertEqual(result["excluded"], ["d5"])
        self.assertEqual(result["wpl"], 100)

    def test_new_tests_he9_not_the_window_average(self):
        curtailed_at_nine = flat(100, he9=5)
        days = week(flat(100), flat(100), flat(100), flat(100), curtailed_at_nine)
        self.assertEqual(wpl_new(days)["excluded"], ["d5"])
        self.assertEqual(wpl_new(days)["wpl"], 100)
        self.assertEqual(wpl_earlier(days)["excluded"], [])

    def test_exactly_35_percent_is_not_below(self):
        days = week(flat(100), flat(100), flat(100), flat(165), flat(35))  # mean 100
        self.assertEqual(wpl_new(days)["excluded"], [])

    def test_three_eligible_days_gives_no_figure(self):
        days = week(flat(100), flat(100), flat(1), flat(1), flat(1))
        for result in (wpl_new(days), wpl_earlier(days)):
            self.assertTrue(result["fallback_required"])
            self.assertIsNone(result["wpl"])
            self.assertEqual(result["excluded"], [])
            self.assertEqual(len(result["eligible"]), 3)

    def test_four_of_five_curtailed_days_are_never_excludable(self):
        days = week(*([flat(100, he9=15)] * 4), flat(100))
        result = wpl_new(days)
        self.assertEqual(result["eligible"], [])
        self.assertAlmostEqual(result["wpl"], 32)


class Input(unittest.TestCase):
    def test_rejects_wrong_day_or_hour_counts_and_bad_values(self):
        good = week(*([flat(1)] * 5))
        for bad in (
            dict(list(good.items())[:4]),
            {**good, "d1": [1] * 23},
            {**good, "d1": flat(1, he3=-1)},
            {**good, "d1": flat(1, he3=float("nan"))},
            {**good, "d1": flat(1, he3=None)},
        ):
            with self.assertRaises(ValueError):
                wpl_new(bad)


if __name__ == "__main__":
    unittest.main()

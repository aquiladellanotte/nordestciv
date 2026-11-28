"""comuni builder: municipal figures brought to the current (2026) codes before any sum (SPEC section 5, rule 5)."""

import unittest

from pipeline.build import comuni as C

# Two old municipalities merged into 024128 (Sovizzo); 022251 was created after 2018, so it is not a crosswalk key.
CROSSWALK = {"024044": "024128", "024103": "024128", "024007": "024007"}
CURRENT = {"024128", "024007", "022251"}


class TargetTest(unittest.TestCase):
    def test_crosswalk_and_codes_created_after_2018(self):
        self.assertEqual(C.target("024044", CROSSWALK, CURRENT), "024128")
        self.assertEqual(C.target("024007", CROSSWALK, CURRENT), "024007")
        self.assertEqual(C.target("022251", CROSSWALK, CURRENT), "022251", "a current code not in the crosswalk")

    def test_unknown_code_raises(self):
        with self.assertRaises(KeyError):
            C.target("099999", CROSSWALK, CURRENT)


class HarmoniseTest(unittest.TestCase):
    def test_mergers_add_up(self):
        out, merged, supp = C.harmonise({"024044": 100, "024103": 50, "024007": 7, "022251": 3}, CROSSWALK, CURRENT)
        self.assertEqual(out, {"024128": 150, "024007": 7, "022251": 3})
        self.assertEqual(merged, {"024128": ["024044", "024103"]})
        self.assertEqual(supp, set())
        self.assertEqual(sum(out.values()), 160)

    def test_records_add_field_by_field(self):
        rows = {"024044": {"a": 1, "b": 2}, "024103": {"a": 10, "b": 20}, "024007": {"a": 0, "b": 1},
                "022251": {"a": 5, "b": 5}}
        out, _, _ = C.harmonise(rows, CROSSWALK, CURRENT)
        self.assertEqual(out["024128"], {"a": 11, "b": 22})

    def test_suppressed_part_makes_the_merger_null_and_flags_it(self):
        out, _, supp = C.harmonise({"024044": None, "024103": 50, "024007": 7, "022251": 3}, CROSSWALK, CURRENT)
        self.assertIsNone(out["024128"], "never reconstructed from the other part")
        self.assertEqual(supp, {"024128"})
        out, _, supp = C.harmonise({"024044": 50, "024103": None, "024007": None, "022251": 3}, CROSSWALK, CURRENT)
        self.assertEqual((out["024128"], out["024007"]), (None, None))
        self.assertEqual(supp, {"024128", "024007"})

    def test_unknown_code_raises(self):
        with self.assertRaises(KeyError):
            C.harmonise({"024044": 1, "024103": 1, "024007": 1, "022251": 1, "099999": 1}, CROSSWALK, CURRENT)

    def test_a_current_municipality_without_a_value_raises(self):
        with self.assertRaises(ValueError):
            C.harmonise({"024044": 1, "024007": 1}, CROSSWALK, CURRENT)

    def test_records_with_different_keys_raise(self):
        with self.assertRaises(ValueError):
            C.harmonise({"024044": {"a": 1}, "024103": {"b": 1}, "024007": {"a": 1}, "022251": {"a": 1}},
                        CROSSWALK, CURRENT)


if __name__ == "__main__":
    unittest.main()

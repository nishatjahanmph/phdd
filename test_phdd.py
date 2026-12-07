import unittest

import phdd

FIELDS = ["id", "age", "ride", "visit"]
ROWS = [
    {"id": "A1", "age": "25", "ride": "yes", "visit": "2026-01-05"},
    {"id": "A2", "age": "31", "ride": "no", "visit": "2026-01-06"},
    {"id": "A3", "age": "", "ride": "yes", "visit": "2026-01-07"},
]
DD = {"variables": [
    {"name": "id", "label": "Client id", "type": "id", "required": True},
    {"name": "age", "label": "Age", "type": "integer", "min": 10, "max": 60},
    {"name": "ride", "label": "Has a ride", "type": "category", "allowed": ["yes", "no"]},
    {"name": "visit", "label": "Visit date", "type": "date"},
]}


class TestPhdd(unittest.TestCase):
    def test_clean_data_passes(self):
        rep = phdd.validate(DD, FIELDS, ROWS)
        self.assertTrue(rep["ok"])
        age = next(v for v in rep["variables"] if v["name"] == "age")
        self.assertEqual(age["missing"], 1)
        self.assertEqual(age["missing_pct"], 33.3)

    def test_problems_are_found(self):
        rows = ROWS + [{"id": "A1", "age": "7", "ride": "maybe", "visit": "05/01/2026"}]
        rep = phdd.validate(DD, FIELDS, rows)
        self.assertFalse(rep["ok"])
        by = {v["name"]: v for v in rep["variables"]}
        self.assertEqual(by["id"]["duplicates"], 1)
        self.assertEqual(by["age"]["invalid"], 1)
        self.assertEqual(by["ride"]["invalid"], 1)
        self.assertEqual(by["visit"]["invalid"], 1)
        self.assertEqual(by["age"]["examples"][0]["line"], 5)

    def test_missing_and_extra_columns(self):
        rep = phdd.validate(DD, ["id", "age", "ride", "zip"], [{"id": "A1", "age": "20", "ride": "yes", "zip": "1"}])
        self.assertEqual(rep["missing_columns"], ["visit"])
        self.assertEqual(rep["undocumented_columns"], ["zip"])
        self.assertFalse(rep["ok"])

    def test_required_missing_fails(self):
        dd = {"variables": [{"name": "age", "label": "Age", "type": "integer", "required": True}]}
        self.assertFalse(phdd.validate(dd, ["age"], [{"age": ""}])["ok"])

    def test_init_infers_types(self):
        dd = phdd.init_dictionary(FIELDS, ROWS)
        types = {v["name"]: v["type"] for v in dd["variables"]}
        self.assertEqual(types, {"id": "category", "age": "category", "ride": "category", "visit": "date"})
        many = [{"n": str(i), "x": str(i * 1.5)} for i in range(40)]
        types = {v["name"]: v["type"] for v in phdd.init_dictionary(["n", "x"], many)["variables"]}
        self.assertEqual(types, {"n": "id", "x": "number"})

    def test_dictionary_checks(self):
        probs = phdd.check_dictionary({"variables": [{"name": "a", "type": "category"}, {"name": "a", "type": "bogus"}]})
        self.assertTrue(any("allowed" in p for p in probs))
        self.assertTrue(any("more than once" in p for p in probs))
        self.assertTrue(any("type must be" in p for p in probs))

    def test_protocol_contains_table(self):
        md = phdd.protocol_markdown({**DD, "title": "Postpartum follow-up"})
        self.assertIn("# Evaluation protocol: Postpartum follow-up", md)
        self.assertIn("| age | Age | integer | 10 to 60 | no |", md)


if __name__ == "__main__":
    unittest.main()

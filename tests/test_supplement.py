"""Tests for merging the giki.edu.pk / prospectus supplement into the dataset."""

import json
import unittest
from pathlib import Path

from backend.app.data_processing.supplement import apply_supplement

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "GIKI_Nexus_dataset" / "out"
PROCESSED = ROOT / "data" / "processed"


class TestApplySupplement(unittest.TestCase):
    def test_fills_gaps_without_overwriting(self):
        courses = [
            {"code": "CS101", "name": "Intro", "description": "Original text", "credits": None},
            {"code": "CS102", "name": "Next", "description": None},
        ]
        supplement = {
            "course_updates": {
                "CS101": {"description": "Replacement text", "credits": "3-0-3", "credits_source": "src"},
                "CS102": {"description": "Filled", "description_source": "src"},
            },
            "new_courses": [{"code": "CS999", "name": "New"}, {"code": "CS101", "name": "Duplicate"}],
        }
        stats = apply_supplement(supplement, [], courses, [])
        by_code = {c["code"]: c for c in courses}
        self.assertEqual(by_code["CS101"]["description"], "Original text")  # never overwritten
        self.assertEqual(by_code["CS101"]["credits"], "3-0-3")              # gap filled
        self.assertEqual(by_code["CS102"]["description"], "Filled")
        self.assertIn("CS999", by_code)
        self.assertEqual(sum(1 for c in courses if c["code"] == "CS101"), 1)  # no duplicate added
        self.assertEqual(stats["courses_added"], 1)

    def test_missing_supplement_is_a_no_op(self):
        courses = [{"code": "CS101"}]
        stats = apply_supplement(None, [], courses, [])
        self.assertEqual(courses, [{"code": "CS101"}])
        self.assertEqual(stats["courses_added"], 0)


class TestSupplementedDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.supplement = json.loads((SEED / "supplement.json").read_text())
        cls.seed_courses = {c["code"]: c for c in json.loads((SEED / "courses.json").read_text())["courses"]}
        cls.courses = {c["code"]: c for c in json.loads((PROCESSED / "courses.json").read_text())["courses"]}
        cls.programs = {p["id"]: p for p in json.loads((PROCESSED / "programs.json").read_text())["programs"]}
        cls.units = {u["id"]: u for u in json.loads((PROCESSED / "units.json").read_text())["units"]}

    def test_seed_descriptions_unchanged(self):
        from backend.app.data_processing.cleaner import clean_course_code

        for code, seed in self.seed_courses.items():
            if seed.get("description"):
                processed = self.courses[clean_course_code(code)]
                self.assertEqual(processed["description"][:30], " ".join(seed["description"].split())[:30], code)

    def test_every_added_value_has_a_source(self):
        for code, upd in self.supplement["course_updates"].items():
            if "description" in upd:
                self.assertTrue(upd.get("description_source", "").startswith("https://giki.edu.pk/"), code)
            if "credit_hours" in upd:
                self.assertTrue(upd.get("credits_source", "").startswith("https://giki.edu.pk/"), code)
        for c in self.supplement["new_courses"]:
            self.assertTrue(c.get("credits_source", "").startswith("https://giki.edu.pk/"), c["code"])
        for p in self.supplement["new_programs"]:
            self.assertTrue(p["source_url"].startswith("https://giki.edu.pk/"), p["id"])
        for uid, u in self.supplement["unit_updates"].items():
            if "description" in u:
                self.assertTrue(u["description_source"].startswith("https://giki.edu.pk/"), uid)

    def test_new_records_reach_processed_data(self):
        for c in self.supplement["new_courses"]:
            self.assertIn(c["code"], self.courses)
            self.assertEqual(self.courses[c["code"]]["unit_mapping_source"], "prefix_based_mapping")
        for p in self.supplement["new_programs"]:
            self.assertIn(p["id"], self.programs)
        self.assertEqual(self.programs["ms-computer-science"]["level"], "MS")
        self.assertEqual(self.programs["bs-computer-science"]["level"], "BS")
        self.assertTrue(self.units["fcse"].get("description"))

    def test_credit_breakdowns_add_up(self):
        """Lecture + lab/3 = credits for every credit string the supplement added."""
        values = [u["credits"] for u in self.supplement["course_updates"].values() if u.get("credits")]
        values += [c["credits"] for c in self.supplement["new_courses"] if c.get("credits")]
        self.assertTrue(values)
        for v in values:
            lec, lab, cr = (int(x) for x in v.split("-"))
            self.assertEqual(cr, lec + round(lab / 3), v)

    def test_program_evidence_is_on_the_cached_page(self):
        """Every added program's evidence quote appears in its page's text."""
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "build_supplement", ROOT / "GIKI_Nexus_dataset" / "scripts" / "build_supplement.py"
        )
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        pages = builder.load_pages()
        for p in self.supplement["new_programs"]:
            text = "\n".join(pages[p["source_url"]])
            self.assertIn(p["evidence"], text, p["id"])
    def test_recovered_publications_are_verbatim_from_profiles(self):
        raw = json.loads((SEED.parent / "raw" / "giki_scrape_raw.json").read_text())
        bodies = {p["slug"]: " ".join((p.get("body") or "").split()) for p in raw["profiles"]}
        seed_authors = {p["faculty_id"] for p in json.loads((SEED / "publications.json").read_text())["publications"]}
        recovered = self.supplement.get("new_publications", [])
        self.assertTrue(recovered)
        for pub in recovered:
            self.assertNotIn(pub["faculty_id"], seed_authors, "only fills people with no publications")
            self.assertIn(" ".join(pub["citation"].split()), bodies[pub["faculty_id"]])
            self.assertTrue(pub["source"].startswith("https://giki.edu.pk/personnel/"))


if __name__ == "__main__":
    unittest.main()

"""Tests for rebuilding faculty qualification entries split by the scrape."""

import json
import unittest
from pathlib import Path

from backend.app.data_processing.cleaner import _DEGREE_START, merge_qualification_fragments

ROOT = Path(__file__).resolve().parent.parent


class TestMergeQualificationFragments(unittest.TestCase):
    def test_continuation_lines_join_the_degree_above(self):
        self.assertEqual(
            merge_qualification_fragments(["Ph.D. Software Engineering, Xi’an Jiaotong University (XJTU)", "China (2023)"]),
            ["Ph.D. Software Engineering, Xi’an Jiaotong University (XJTU), China (2023)"],
        )

    def test_credentials_and_postdocs_stay_separate(self):
        out = merge_qualification_fragments(
            ["BSc (Engineering) 1980", "University of Engineering and Technology, Lahore", "CEng (London)",
             "PEng (PEC)", "D.Phil. 1991", "University of Oxford, UK", "Post-Doctorate (MIT)"]
        )
        self.assertEqual(
            out,
            ["BSc (Engineering) 1980, University of Engineering and Technology, Lahore", "CEng (London)",
             "PEng (PEC)", "D.Phil. 1991, University of Oxford, UK", "Post-Doctorate (MIT)"],
        )

    def test_section_headings_end_the_list(self):
        out = merge_qualification_fragments(["PhD in Materials Science", "University of Tsukuba", "Current Research Focus", "High Entropy Alloys"])
        self.assertEqual(out, ["PhD in Materials Science, University of Tsukuba"])

    def test_prose_entries_are_not_merged_together(self):
        out = merge_qualification_fragments(["He completed his MS at X.", "He earned his MBA at Y."])
        self.assertEqual(len(out), 2)

    def test_processed_faculty_entries_start_with_a_degree(self):
        faculty = json.loads((ROOT / "data" / "processed" / "faculty.json").read_text())["faculty"]
        odd_profiles = {
            f["id"] for f in faculty for q in (f.get("qualifications") or []) if not _DEGREE_START.match(q)
        }
        # Only one profile is written as prose sentences
        self.assertLessEqual(len(odd_profiles), 1, odd_profiles)


if __name__ == "__main__":
    unittest.main()

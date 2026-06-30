"""Unit tests for the merger module."""
import unittest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.models import Candidate, Skill, Experience, Education, Links, ProvenanceItem
from src.merger import merge_candidates


class TestMerger(unittest.TestCase):

    def _make_candidate(self, name, emails=None, phones=None, skills=None,
                        experience=None, education=None, source_ext=".json",
                        headline=None, years_exp=None):
        c = Candidate()
        c.full_name = name
        c.emails = emails or []
        c.phones = phones or []
        c.skills = skills or []
        c.experience = experience or []
        c.education = education or []
        c.headline = headline
        c.years_experience = years_exp
        c.provenance = [ProvenanceItem(field="full_name", source=f"test{source_ext}", method="test")]
        return c

    def test_merge_two_records_same_candidate(self):
        c1 = self._make_candidate("Alice Smith", emails=["alice@a.com"], source_ext=".csv")
        c2 = self._make_candidate("Alice Smith", emails=["alice@b.com"], source_ext=".json",
                                  skills=[Skill(name="Python", confidence=0.9, sources=["ats"])])

        merged = merge_candidates([c1, c2])
        self.assertEqual(len(merged), 1)

        m = merged[0]
        self.assertEqual(m.full_name, "Alice Smith")
        self.assertIn("alice@a.com", m.emails)
        self.assertIn("alice@b.com", m.emails)
        self.assertEqual(len(m.skills), 1)
        self.assertEqual(m.skills[0].name, "Python")

    def test_distinct_candidates_stay_separate(self):
        c1 = self._make_candidate("Alice Smith", emails=["alice@a.com"])
        c2 = self._make_candidate("Bob Jones", emails=["bob@b.com"])

        merged = merge_candidates([c1, c2])
        self.assertEqual(len(merged), 2)

    def test_phone_dedup(self):
        c1 = self._make_candidate("Alice Smith", phones=["+15551234567"])
        c2 = self._make_candidate("Alice Smith", phones=["+15551234567", "+15559876543"])

        merged = merge_candidates([c1, c2])
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0].phones), 2)

    def test_skill_merge_keeps_higher_confidence(self):
        s1 = Skill(name="Python", confidence=0.5, sources=["txt"])
        s2 = Skill(name="Python", confidence=0.9, sources=["ats"])

        c1 = self._make_candidate("Alice Smith", skills=[s1], source_ext=".txt")
        c2 = self._make_candidate("Alice Smith", skills=[s2], source_ext=".json")

        merged = merge_candidates([c1, c2])
        python_skill = [s for s in merged[0].skills if s.name == "Python"]
        self.assertEqual(len(python_skill), 1)
        self.assertEqual(python_skill[0].confidence, 0.9)

    def test_experience_merge_dedup(self):
        e1 = Experience(company="TechCorp", title="SWE")
        e2 = Experience(company="TechCorp", title="SWE", start="2023-01", end="Present")

        c1 = self._make_candidate("Alice Smith", experience=[e1], source_ext=".csv")
        c2 = self._make_candidate("Alice Smith", experience=[e2], source_ext=".txt")

        merged = merge_candidates([c1, c2])
        self.assertEqual(len(merged[0].experience), 1)
        # Should keep the version with dates
        self.assertEqual(merged[0].experience[0].start, "2023-01")

    def test_empty_input(self):
        self.assertEqual(merge_candidates([]), [])

    def test_overall_confidence_average(self):
        c1 = self._make_candidate("Alice Smith", source_ext=".json")  # 0.9
        c2 = self._make_candidate("Alice Smith", source_ext=".txt")   # 0.5

        merged = merge_candidates([c1, c2])
        self.assertAlmostEqual(merged[0].overall_confidence, 0.7, places=1)


if __name__ == "__main__":
    unittest.main()

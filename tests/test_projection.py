"""Unit tests for the projection module."""
import unittest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.models import Candidate, Skill, Links, ProvenanceItem
from src.projection import project, ProjectionError


class TestProjection(unittest.TestCase):

    def _sample_candidate(self):
        c = Candidate()
        c.full_name = "Alice Smith"
        c.emails = ["alice@a.com", "alice@b.com"]
        c.phones = ["+15551234567"]
        c.links = Links(github="https://github.com/alicesmith", portfolio="https://alicesmith.dev")
        c.skills = [
            Skill(name="Python", confidence=0.9, sources=["ats"]),
            Skill(name="React", confidence=0.7, sources=["github"]),
        ]
        c.headline = "Software Engineer"
        c.years_experience = 3.0
        c.overall_confidence = 0.8
        c.provenance = [ProvenanceItem(field="full_name", source="test.json", method="json-exact")]
        return c

    def test_default_config_all_fields(self):
        config = {
            "fields": [
                {"path": "full_name", "type": "string", "required": True},
                {"path": "emails", "type": "string[]"},
            ],
            "include_confidence": True,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertEqual(result["full_name"], "Alice Smith")
        self.assertEqual(result["emails"], ["alice@a.com", "alice@b.com"])
        self.assertIn("overall_confidence", result)
        self.assertNotIn("provenance", result)

    def test_rename_field_via_from(self):
        config = {
            "fields": [
                {"path": "candidate_name", "from": "full_name", "type": "string"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertEqual(result["candidate_name"], "Alice Smith")
        self.assertNotIn("full_name", result)

    def test_indexed_access(self):
        config = {
            "fields": [
                {"path": "primary_email", "from": "emails[0]", "type": "string"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertEqual(result["primary_email"], "alice@a.com")

    def test_dot_notation_access(self):
        config = {
            "fields": [
                {"path": "gh", "from": "links.github", "type": "string"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertEqual(result["gh"], "https://github.com/alicesmith")

    def test_array_map_access(self):
        config = {
            "fields": [
                {"path": "skill_names", "from": "skills[].name", "type": "string[]"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertIn("Python", result["skill_names"])
        self.assertIn("React", result["skill_names"])

    def test_on_missing_null(self):
        config = {
            "fields": [
                {"path": "missing_field", "from": "nonexistent", "type": "string"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(self._sample_candidate(), config)
        self.assertIn("missing_field", result)
        self.assertIsNone(result["missing_field"])

    def test_on_missing_omit(self):
        config = {
            "fields": [
                {"path": "missing_field", "from": "nonexistent", "type": "string"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "omit",
        }
        result = project(self._sample_candidate(), config)
        self.assertNotIn("missing_field", result)

    def test_on_missing_error(self):
        config = {
            "fields": [
                {"path": "missing_field", "from": "nonexistent", "type": "string", "required": True},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "error",
        }
        with self.assertRaises(ProjectionError):
            project(self._sample_candidate(), config)

    def test_normalize_e164(self):
        c = self._sample_candidate()
        c.phones = ["5559876543"]  # not yet E.164
        config = {
            "fields": [
                {"path": "phone", "from": "phones[0]", "type": "string", "normalize": "E.164"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(c, config)
        self.assertEqual(result["phone"], "+15559876543")

    def test_normalize_canonical_skills(self):
        c = self._sample_candidate()
        c.skills = [Skill(name="reactjs", confidence=0.9, sources=["x"])]
        config = {
            "fields": [
                {"path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "null",
        }
        result = project(c, config)
        self.assertEqual(result["skills"], ["React"])


if __name__ == "__main__":
    unittest.main()

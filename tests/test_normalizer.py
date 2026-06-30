"""Unit tests for the normalizer module."""
import unittest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.normalizer import normalize_phone, normalize_date, normalize_skill, normalize_country


class TestNormalizePhone(unittest.TestCase):
    def test_us_10_digit(self):
        self.assertEqual(normalize_phone("(555) 123-4567"), "+15551234567")

    def test_already_e164(self):
        self.assertEqual(normalize_phone("+15551234567"), "+15551234567")

    def test_dashes_and_spaces(self):
        self.assertEqual(normalize_phone("+1 (555) 019-2834"), "+15550192834")

    def test_dots(self):
        self.assertEqual(normalize_phone("555.987.6543"), "+15559876543")

    def test_empty(self):
        self.assertEqual(normalize_phone(""), "")

    def test_no_digits(self):
        self.assertEqual(normalize_phone("no phone"), "")

    def test_international(self):
        self.assertEqual(normalize_phone("+44 20 7946 0958"), "+442079460958")


class TestNormalizeDate(unittest.TestCase):
    def test_yyyy_mm(self):
        self.assertEqual(normalize_date("2024-03"), "2024-03")

    def test_yyyy_mm_dd(self):
        self.assertEqual(normalize_date("2024-03-15"), "2024-03")

    def test_present(self):
        self.assertEqual(normalize_date("present"), "Present")

    def test_month_name_year(self):
        self.assertEqual(normalize_date("June 2023"), "2023-06")

    def test_abbreviated_month(self):
        self.assertEqual(normalize_date("Jan 2020"), "2020-01")

    def test_year_only(self):
        self.assertEqual(normalize_date("2022"), "2022-01")

    def test_empty(self):
        self.assertEqual(normalize_date(""), "")


class TestNormalizeSkill(unittest.TestCase):
    def test_react_variants(self):
        self.assertEqual(normalize_skill("reactjs"), "React")
        self.assertEqual(normalize_skill("ReactJS"), "React")
        self.assertEqual(normalize_skill("react.js"), "React")

    def test_python(self):
        self.assertEqual(normalize_skill("python"), "Python")
        self.assertEqual(normalize_skill("Python3"), "Python")

    def test_unknown_skill(self):
        self.assertEqual(normalize_skill("Kubernetes"), "Kubernetes")

    def test_empty(self):
        self.assertEqual(normalize_skill(""), "")


class TestNormalizeCountry(unittest.TestCase):
    def test_full_name(self):
        self.assertEqual(normalize_country("United States"), "US")

    def test_abbreviation(self):
        self.assertEqual(normalize_country("UK"), "GB")

    def test_already_iso(self):
        self.assertEqual(normalize_country("DE"), "DE")

    def test_empty(self):
        self.assertEqual(normalize_country(""), "")


if __name__ == "__main__":
    unittest.main()

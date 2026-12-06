import unittest

from intelligence.categories import related_categories


class Categories(unittest.TestCase):
    def test_known_references(self):
        cases = {
            "Burlington": ["vintage store", "discount store"],
            "Starbucks": ["independent cafe"],
            "Barnes & Noble": ["local bookstore", "used bookstore"],
            "museum": ["gallery", "art supply store"],
            "Italian restaurant": ["bakery", "dessert cafe"],
        }
        for reference, expected in cases.items():
            with self.subTest(reference=reference):
                self.assertEqual(related_categories(reference), expected)

    def test_ignores_case_and_extra_whitespace(self):
        self.assertEqual(
            related_categories(" \tBaRnEs   &\nNOBLE "),
            ["local bookstore", "used bookstore"],
        )

    def test_unknown_and_blank_references(self):
        for reference in ("unknown business", " \t "):
            with self.subTest(reference=reference):
                self.assertEqual(related_categories(reference), [])

    def test_returned_list_can_be_changed_without_affecting_future_lookups(self):
        related_categories("museum").clear()
        self.assertEqual(related_categories("museum"), ["gallery", "art supply store"])

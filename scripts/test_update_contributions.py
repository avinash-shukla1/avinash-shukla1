import unittest
from datetime import date
from update_contributions import parse_count, render, update_readme

class CalendarTests(unittest.TestCase):
    def test_parse_exact_heading(self):
        html = '<h2 id="js-contribution-activity-description"> 1,346\n contributions in 2026 </h2>'
        self.assertEqual(parse_count(html, 2026), 1346)

    def test_reject_error_and_wrong_year(self):
        for html in ("Rate limited", '<h2 id="js-contribution-activity-description">500 contributions in 2025</h2>'):
            with self.assertRaises(ValueError):
                parse_count(html, 2026)

    def test_idempotency_and_new_year(self):
        body = "Before\n" + render({2026: 1}, "2026-12-27") + "\nAfter"
        self.assertEqual(update_readme(body, {2026: 1}, date(2026, 12, 28)), body)
        changed = update_readme(body, {2026: 1, 2027: 2}, date(2027, 1, 2))
        self.assertIn("**3 total contributions**", changed)
        self.assertIn("[2027]", changed)
        self.assertTrue(changed.startswith("Before\n"))
        self.assertTrue(changed.endswith("\nAfter"))

if __name__ == "__main__":
    unittest.main()

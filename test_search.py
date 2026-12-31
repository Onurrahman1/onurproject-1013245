import unittest
from helpers import linear_search, sort_applications

class SearchAndSortTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'id': 1, 'company': 'Acme', 'job_title': 'Engineer', 'applied_date': '2024-01-01'},
            {'id': 3, 'company': 'Beta', 'job_title': 'Designer', 'applied_date': '2024-01-01'},
            {'id': 2, 'company': 'Gamma', 'job_title': 'Engineer', 'applied_date': '2025-01-01'},
        ]

    def test_search_trims_and_ignores_case(self):
        self.assertEqual([r['id'] for r in linear_search(self.rows, ' ENGINEER ')], [1, 2])
        self.assertEqual([r['id'] for r in linear_search(self.rows, ' beta ')], [3])
        self.assertEqual(linear_search(self.rows, ''), self.rows)
        self.assertEqual(linear_search(self.rows, 'missing'), [])

    def test_sort_uses_date_then_id_without_mutation(self):
        original = self.rows[:]
        self.assertEqual([r['id'] for r in sort_applications(self.rows)], [2, 3, 1])
        self.assertEqual(self.rows, original)
        self.assertEqual(sort_applications([]), [])

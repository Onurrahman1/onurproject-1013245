import unittest
from helpers import validate_application

class ValidationTests(unittest.TestCase):
    def test_valid_form_and_invalid_status(self):
        form = {'company': 'Acme', 'job_title': 'Engineer', 'applied_date': '2024-02-29', 'status': 'Applied', 'notes': ''}
        self.assertIsNone(validate_application(form))
        form['status'] = 'Unknown'
        self.assertEqual(validate_application(form), 'Choose a valid status.')

    def test_invalid_date_and_length(self):
        form = {'company': 'Acme', 'job_title': 'Engineer', 'applied_date': '2023-02-29', 'status': 'Applied', 'notes': ''}
        self.assertEqual(validate_application(form), 'Enter a valid application date.')
        form['applied_date'] = '2024-02-29'
        form['company'] = 'x' * 101
        self.assertEqual(validate_application(form), 'One of the fields is too long.')

    def test_whitespace_company_is_rejected(self):
        form = {'company': '   ', 'job_title': 'Engineer', 'applied_date': '2024-01-01', 'status': 'Applied'}
        self.assertEqual(validate_application(form), 'Company and job title are required.')

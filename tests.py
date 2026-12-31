import os
import tempfile
import unittest

# Import the app with a temporary database, never the user's database.
_initial = tempfile.TemporaryDirectory()
_previous = os.environ.get('DATABASE_PATH')
os.environ['DATABASE_PATH'] = os.path.join(_initial.name, 'initial.db')
import app as module
if _previous is None:
    del os.environ['DATABASE_PATH']
else:
    os.environ['DATABASE_PATH'] = _previous
from helpers import linear_search, sort_applications, validate_application

class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        module.DATABASE = os.path.join(self.temp.name, 'test.db')
        module.app.config.update(TESTING=True)
        with module.app.app_context():
            with open(os.path.join(module.app.root_path, 'schema.sql'), encoding='utf-8') as schema:
                module.get_db().executescript(schema.read())
            module.get_db().commit()
        self.client = module.app.test_client()
        self.client.get('/login')

    def tearDown(self):
        self.temp.cleanup()

    def post(self, path, data=None):
        with self.client.session_transaction() as sess:
            token = sess['csrf_token']
        values = dict(data or {}, csrf_token=token)
        return self.client.post(path, data=values, follow_redirects=True)

    def register_login(self, name):
        self.post('/register', {'username': name, 'password': 'password123', 'confirm': 'password123'})
        return self.post('/login', {'username': name, 'password': 'password123'})

    def test_helpers(self):
        rows = [{'id': 1, 'company': 'Acme', 'job_title': 'Engineer', 'applied_date': '2024-01-01'}, {'id': 2, 'company': 'Beta', 'job_title': 'Designer', 'applied_date': '2025-02-01'}]
        self.assertEqual([r['id'] for r in linear_search(rows, 'ACM')], [1])
        self.assertEqual([r['id'] for r in sort_applications(rows)], [2, 1])
        self.assertIsNotNone(validate_application({'company': '', 'job_title': 'X'}))

    def test_auth_validation_and_csrf(self):
        self.assertEqual(self.client.get('/').status_code, 302)
        self.assertEqual(self.client.post('/login', data={}).status_code, 400)
        response = self.post('/register', {'username': 'a', 'password': 'short', 'confirm': 'short'})
        self.assertIn(b'password of 8', response.data)
        self.register_login('alice')
        with module.app.app_context():
            stored = module.get_db().execute('SELECT password_hash FROM users WHERE username = ?', ('alice',)).fetchone()[0]
        self.assertNotEqual(stored, 'password123')
        response = self.post('/applications/new', {'company': '', 'job_title': 'X', 'applied_date': '2024-01-01', 'status': 'Applied'})
        self.assertIn(b'required', response.data)

    def test_crud_search_board_statistics_and_isolation(self):
        self.register_login('alice')
        first = {'company': 'Acme', 'job_title': 'Engineer', 'applied_date': '2024-01-01', 'status': 'Applied', 'notes': 'First'} 
        second = {'company': 'Beta', 'job_title': 'Designer', 'applied_date': '2025-02-01', 'status': 'Offer', 'notes': ''}
        self.post('/applications/new', first)
        response = self.post('/applications/new', second)
        self.assertLess(response.data.index(b'Beta'), response.data.index(b'Acme'))
        result = self.client.get('/?q=acme')
        self.assertIn(b'Acme', result.data)
        self.assertNotIn(b'Beta', result.data)
        first['status'] = 'Interview'
        self.post('/applications/1/edit', first)
        self.assertIn(b'Acme', self.client.get('/board').data)
        stats = self.client.get('/statistics')
        self.assertIn(b'Interview', stats.data)
        self.assertIn(b'Acme', stats.data)
        self.post('/logout')
        self.assertEqual(self.client.get('/board').status_code, 302)
        self.register_login('bob')
        self.assertNotIn(b'Acme', self.client.get('/').data)
        self.assertEqual(self.client.get('/applications/1/edit').status_code, 404)
        self.post('/logout')
        self.post('/login', {'username': 'alice', 'password': 'password123'})
        self.post('/applications/1/delete')
        self.assertNotIn(b'Acme', self.client.get('/').data)
        with module.app.app_context():
            count = module.get_db().execute('SELECT COUNT(*) FROM status_updates WHERE application_id = ?', (1,)).fetchone()[0]
        self.assertEqual(count, 0)

if __name__ == '__main__':
    unittest.main()

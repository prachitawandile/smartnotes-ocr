"""Unit and integration test suite covering auth, note CRUD, search, exports, and LLM mocks."""

import os
import sys
import unittest
import tempfile
import io

# Ensure workspace root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from unittest.mock import patch, MagicMock
from app import create_app
from database.db import init_db, get_user_by_email

class SmartNotesTestCase(unittest.TestCase):
    """End-to-end Flask test suite using isolated temporary SQLite databases."""

    def setUp(self):
        """Create a fresh temporary database and upload directory for each test."""
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        self.test_upload_dir = tempfile.mkdtemp()
        self.test_orig_dir = os.path.join(self.test_upload_dir, 'original')
        self.test_proc_dir = os.path.join(self.test_upload_dir, 'processed')
        os.makedirs(self.test_orig_dir, exist_ok=True)
        os.makedirs(self.test_proc_dir, exist_ok=True)

        self.app = create_app({
            'TESTING': True,
            'DATABASE_PATH': self.db_path,
            'UPLOAD_FOLDER': self.test_upload_dir,
            'ORIGINAL_FOLDER': self.test_orig_dir,
            'PROCESSED_FOLDER': self.test_proc_dir,
            'SECRET_KEY': 'test-secret-key'
        })
        self.client = self.app.test_client()

        with self.app.app_context():
            init_db(self.db_path)

    def tearDown(self):
        """Remove temporary test database and upload directory after each test."""
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        import shutil
        shutil.rmtree(self.test_upload_dir, ignore_errors=True)

    def _register_user(self, name, email, password='password123'):
        """Register and log in a test student account."""
        return self.client.post('/register', data={
            'name': name,
            'email': email,
            'password': password,
            'confirm_password': password
        })

    # 1. Registration Test
    def test_user_registration(self):
        """Verify new user registration creates the DB record and redirects to dashboard."""
        response = self.client.post('/register', data={
            'name': 'Test Student',
            'email': 'student@university.edu',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard', response.data)

        with self.app.app_context():
            user = get_user_by_email('student@university.edu')
            self.assertIsNotNone(user)
            self.assertEqual(user['name'], 'Test Student')

    # 2. Registration Validation (mismatched password)
    def test_registration_mismatched_password(self):
        """Verify registration rejects mismatched password confirmation."""
        response = self.client.post('/register', data={
            'name': 'Test Student',
            'email': 'student2@university.edu',
            'password': 'password123',
            'confirm_password': 'mismatchPassword'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Passwords do not match', response.data)

    # 3. Login and Logout Test
    def test_login_and_logout(self):
        """Verify valid login, logout, and invalid-password rejection."""
        self._register_user('Login Tester', 'login@university.edu')
        self.client.get('/logout')

        resp_login = self.client.post('/login', data={
            'email': 'login@university.edu',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(resp_login.status_code, 200)
        self.assertIn(b'Dashboard', resp_login.data)

        self.client.get('/logout')
        resp_fail = self.client.post('/login', data={
            'email': 'login@university.edu',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        self.assertIn(b'Invalid email or password', resp_fail.data)

    # 4. Note Creation and Retrieval
    def test_note_creation_and_retrieval(self):
        """Verify saving a note via JSON and viewing its detail page."""
        self._register_user('Note Author', 'author@test.edu')

        save_resp = self.client.post('/notes/save', json={
            'title': 'Binary Search Tree Notes',
            'subject': 'Data Structures',
            'topic': 'Trees',
            'extracted_text': 'A BST keeps keys in sorted order for fast lookup.',
            'ocr_confidence': 92.5,
            'tags': ['BST', 'Trees', 'Search']
        })
        self.assertEqual(save_resp.status_code, 200)
        data = save_resp.get_json()
        self.assertTrue(data['success'])
        note_id = data['note_id']

        detail_resp = self.client.get(f'/notes/{note_id}')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIn(b'Binary Search Tree Notes', detail_resp.data)
        self.assertIn(b'Data Structures', detail_resp.data)

    # 5. Note Editing Test
    def test_note_editing(self):
        """Verify editing an existing note updates its title and body."""
        self._register_user('Editor Student', 'editor@test.edu')

        save_resp = self.client.post('/notes/save', json={
            'title': 'Original Title',
            'subject': 'Python',
            'topic': 'Basics',
            'extracted_text': 'Original uncorrected text.',
            'tags': ['Python']
        })
        note_id = save_resp.get_json()['note_id']

        edit_resp = self.client.post(f'/notes/{note_id}/edit', data={
            'title': 'Corrected Title',
            'subject': 'Python',
            'topic': 'Advanced File IO',
            'extracted_text': 'Corrected extracted text with details.',
            'tags': 'Python, FileIO, Advanced'
        }, follow_redirects=True)

        self.assertEqual(edit_resp.status_code, 200)
        self.assertIn(b'Corrected Title', edit_resp.data)
        self.assertIn(b'Corrected extracted text', edit_resp.data)

    # 6. Note Deletion Test
    def test_note_deletion(self):
        """Verify deleting a note removes it from the user's library."""
        self._register_user('Delete Tester', 'delete@test.edu')

        save_resp = self.client.post('/notes/save', json={
            'title': 'Note To Be Deleted',
            'subject': 'DBMS',
            'extracted_text': 'This note should be deleted.'
        })
        note_id = save_resp.get_json()['note_id']

        del_resp = self.client.post(f'/notes/{note_id}/delete', follow_redirects=True)
        self.assertEqual(del_resp.status_code, 200)
        self.assertIn(b'Note deleted successfully', del_resp.data)

        get_resp = self.client.get(f'/notes/{note_id}', follow_redirects=True)
        self.assertIn(b'Note not found or unauthorized access', get_resp.data)

    # 7. Search Test
    def test_note_search(self):
        """Verify dashboard keyword search filters notes accurately."""
        self._register_user('Search Tester', 'search@test.edu')

        self.client.post('/notes/save', json={
            'title': 'Operating System Deadlocks',
            'subject': 'Operating Systems',
            'extracted_text': 'Bankers algorithm prevents deadlocks in multi-process systems.'
        })
        self.client.post('/notes/save', json={
            'title': 'Computer Networks OSI',
            'subject': 'Computer Networks',
            'extracted_text': 'Transport layer uses TCP and UDP.'
        })

        search_resp = self.client.get('/dashboard?q=Bankers')
        self.assertEqual(search_resp.status_code, 200)
        self.assertIn(b'Operating System Deadlocks', search_resp.data)
        self.assertNotIn(b'Computer Networks OSI', search_resp.data)

    # 8. Unauthorized Access Protection Test
    def test_unauthorized_note_access_protection(self):
        """Verify one user cannot view another user's private note."""
        self._register_user('User One', 'user1@test.edu')
        save_resp = self.client.post('/notes/save', json={
            'title': 'Secret Personal Notes',
            'subject': 'Other',
            'extracted_text': 'Confidential exam prep'
        })
        user1_note_id = save_resp.get_json()['note_id']

        self.client.get('/logout')
        self._register_user('User Two', 'user2@test.edu')

        intrude_resp = self.client.get(f'/notes/{user1_note_id}', follow_redirects=True)
        self.assertIn(b'Note not found or unauthorized access', intrude_resp.data)
        self.assertNotIn(b'Confidential exam prep', intrude_resp.data)

    # 9. Invalid Upload Format Test
    def test_invalid_upload_format(self):
        """Verify non-image uploads are rejected with HTTP 400."""
        self._register_user('Upload Tester', 'upload@test.edu')

        fake_txt = (io.BytesIO(b'Some random text'), 'document.txt')
        resp = self.client.post('/notes/upload-image', data={'image': fake_txt}, content_type='multipart/form-data')
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Unsupported file format', data['error'])

    # 10. Note TXT and PDF Export Test
    def test_note_exports(self):
        """Verify TXT and PDF export endpoints return valid downloadable payloads."""
        self._register_user('Export Tester', 'export@test.edu')

        save_resp = self.client.post('/notes/save', json={
            'title': 'Export Test Note',
            'subject': 'Java',
            'topic': 'Exceptions',
            'extracted_text': 'Try catch finally block handles exceptions.',
            'tags': ['Java', 'Exceptions']
        })
        note_id = save_resp.get_json()['note_id']

        txt_resp = self.client.get(f'/notes/{note_id}/export/txt')
        self.assertEqual(txt_resp.status_code, 200)
        self.assertEqual(txt_resp.mimetype, 'text/plain')
        self.assertIn(b'SMARTNOTES', txt_resp.data)
        self.assertIn(b'Export Test Note', txt_resp.data)

        pdf_resp = self.client.get(f'/notes/{note_id}/export/pdf')
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.mimetype, 'application/pdf')
        self.assertTrue(pdf_resp.data.startswith(b'%PDF'))

    # 11. LLM Key Verification Test
    @patch('requests.get')
    def test_llm_verify_key_endpoint(self, mock_get):
        """Verify Gemini key validation endpoint handles mocked HTTP 200 success."""
        self._register_user('LLM Tester', 'llm@test.edu')

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_get.return_value = mock_resp

        res = self.client.post('/api/verify-llm-key', json={
            'api_key': 'AIzaSyTestValidKey',
            'save_to_session': True
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['valid'])
        self.assertIn('connected successfully', data['message'])

    # 12. LLM Text Polish Test
    @patch('requests.post')
    def test_llm_polish_endpoint(self, mock_post):
        """Verify AI text polishing endpoint returns cleaned text from mocked Gemini response."""
        self._register_user('Polish Tester', 'polish@test.edu')

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            'candidates': [
                {'content': {'parts': [{'text': 'JavaScript is a client-side programming language.'}]}}
            ]
        }
        mock_post.return_value = mock_resp

        res = self.client.post('/notes/polish-text', json={
            'text': 'JawaSrpt is a clienl-side programing languag',
            'api_key': 'AIzaSyTestKey'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['text'], 'JavaScript is a client-side programming language.')

    # 13. LLM Vision Extraction Function Test
    @patch('requests.post')
    def test_llm_extract_handwriting_mocked(self, mock_post):
        """Verify Gemini vision extraction helper parses mocked API response cleanly."""
        from ocr.llm_extraction import extract_handwriting_gemini

        # Create temporary dummy image file
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tf:
            tf.write(b'\xff\xd8\xff\xe0\x00\x10JFIF' + b'\x00' * 50)
            dummy_img_path = tf.name

        try:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                'candidates': [
                    {'content': {'parts': [{'text': '# Data Structures\n\nStack is LIFO order.'}]}}
                ]
            }
            mock_post.return_value = mock_resp

            result = extract_handwriting_gemini(dummy_img_path, api_key='AIzaSyDummyKey')
            self.assertTrue(result['success'])
            self.assertIn('Data Structures', result['text'])
            self.assertEqual(result['confidence'], 98.5)
            self.assertIn('Gemini Vision AI', result['engine_used'])
        finally:
            if os.path.exists(dummy_img_path):
                os.remove(dummy_img_path)

if __name__ == '__main__':
    unittest.main()


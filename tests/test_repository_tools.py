"""Tests for new recovery tooling only. Never import the recovered backend or agent."""
from pathlib import Path
import hashlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import static_check
import verify_import
import readiness_gate


class ManifestTests(unittest.TestCase):
    def test_reject_parent_traversal(self):
        with self.assertRaises(ValueError):
            verify_import.safe_path(Path.cwd(), '../outside')

    def test_reject_absolute_path(self):
        with self.assertRaises(ValueError):
            verify_import.safe_path(Path.cwd(), '/etc/passwd')

    def test_reject_windows_escape(self):
        with self.assertRaises(ValueError):
            verify_import.safe_path(Path.cwd(), 'C:\\outside')

    def test_valid_bytes_and_changed_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            body = b'recovered source fixture\n'
            (root / 'sample.txt').write_bytes(body)
            entry = {'repository_path': 'sample.txt', 'size_bytes': len(body),
                     'sha256': hashlib.sha256(body).hexdigest()}
            self.assertEqual(verify_import.verify_entries(root, [entry]), [])
            (root / 'sample.txt').write_bytes(b'changed')
            self.assertTrue(verify_import.verify_entries(root, [entry]))

    def test_missing_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            entry = {'repository_path': 'missing.txt', 'size_bytes': 0,
                     'sha256': hashlib.sha256(b'').hexdigest()}
            self.assertTrue(verify_import.verify_entries(Path(temp), [entry]))

    def test_duplicate_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            entry = {'repository_path': 'missing.txt', 'size_bytes': 0, 'sha256': ''}
            result = verify_import.verify_entries(Path(temp), [entry, entry])
            self.assertTrue(any('Duplicate' in item for item in result))


class StaticInspectionTests(unittest.TestCase):
    def test_ast_parse_does_not_execute_source(self):
        tree = static_check.parse_python('raise RuntimeError("must not execute")\n')
        self.assertEqual(len(tree.body), 1)

    def test_invalid_syntax_is_rejected(self):
        with self.assertRaises(SyntaxError):
            static_check.parse_python('def broken(:\n')

    def test_live_env_forbidden_and_example_allowed(self):
        self.assertTrue(static_check.forbidden_path(Path('config/openshield.env')))
        self.assertFalse(static_check.forbidden_path(Path('config/openshield.env.example')))

    def test_artifacts_and_backups_forbidden(self):
        for name in ['release.rpm', 'image.vmdk', 'state.db', 'main.py.4', 'main.py.before-change']:
            with self.subTest(name=name):
                self.assertTrue(static_check.forbidden_path(Path(name)))

    def test_private_key_header_pattern(self):
        synthetic = '-----BEGIN ' + 'PRIVATE KEY-----\nnot-a-key\n'
        self.assertIn('private-key header', static_check.secret_labels(synthetic))

    def test_ordinary_text_has_no_secret_match(self):
        self.assertEqual(static_check.secret_labels('GEMINI_API_KEY=\n'), [])


class ReadinessTests(unittest.TestCase):
    def test_recovery_is_not_release_approval(self):
        state = {'state': 'recovered-unvalidated', 'blockers': [{'id': 'fixture', 'status': 'open'}]}
        self.assertTrue(readiness_gate.evaluate(state))

    def test_closure_requires_evidence_and_reviewer(self):
        state = {'state': 'validated', 'runtime_validated': True, 'deployment_approved': True,
                 'author_review_complete': True, 'blockers': [{'id': 'fixture', 'status': 'closed'}]}
        self.assertTrue(readiness_gate.evaluate(state))
        state['blockers'][0].update(verification_evidence=['synthetic-test-fixture'], reviewer='test-fixture')
        self.assertEqual(readiness_gate.evaluate(state), [])


if __name__ == '__main__':
    unittest.main()

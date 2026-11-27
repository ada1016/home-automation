import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from server import load_credentials


class CredentialTests(unittest.TestCase):
    def test_yaml_preserves_leading_zero_and_takes_precedence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'secrets.yaml'
            path.write_text('gas_user_id: 1234\ngas_phone_zone: 02\ngas_phone_number: "0123456"\n')
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(load_credentials(path), ('1234', '02', '0123456'))
            with patch.dict(os.environ, {'GAS_PHONE_ZONE': '03'}, clear=True):
                self.assertEqual(load_credentials(path), ('1234', '02', '0123456'))

    def test_environment_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'secrets.yaml'
            path.write_text('gas_user_id: 1234\n')
            with patch.dict(os.environ, {'GAS_PHONE_ZONE': '03', 'GAS_PHONE_NUMBER': '0123456'}, clear=True):
                self.assertEqual(load_credentials(path), ('1234', '03', '0123456'))

    def test_missing_file_is_empty(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(load_credentials(Path('/nonexistent/gas-secrets.yaml')), ('', '', ''))

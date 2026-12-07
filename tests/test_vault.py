import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidTag
import vault

class VaultTests(unittest.TestCase):
    def test_encrypted_rotation_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            key=Path(d)/"master"
            key.write_bytes(os.urandom(32))
            key.chmod(0o600)
            with patch.dict(os.environ,{"MOTES_VAULT_KEY_FILE":str(key)}), sqlite3.connect(":memory:") as c:
                vault.init(c)
                vault.put(c,"p1","test-secret")
                first=c.execute("SELECT nonce,ciphertext FROM provider_secrets").fetchone()
                self.assertNotIn(b"test-secret",first[1])
                self.assertEqual(vault.get(c,"p1"),"test-secret")
                vault.put(c,"p1","test-secret")
                second=c.execute("SELECT nonce,ciphertext FROM provider_secrets").fetchone()
                self.assertNotEqual(first,second)
                c.execute("INSERT INTO provider_secrets VALUES(?,?,?)",("p2",*second))
                with self.assertRaises(InvalidTag):vault.get(c,"p2")
                vault.remove(c,"p1")
                self.assertFalse(vault.configured(c,"p1"))
                key.chmod(0o644)
                with self.assertRaises(RuntimeError):vault.put(c,"p3","secret")
    def test_missing_master(self):
        with patch.dict(os.environ,{"MOTES_VAULT_KEY_FILE":""}),sqlite3.connect(":memory:") as c:
            vault.init(c)
            with self.assertRaises(RuntimeError):vault.put(c,"p","secret")
            self.assertFalse(vault.configured(c,"p"))

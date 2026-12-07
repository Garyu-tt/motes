"""Provider credential vault. Master key must be provisioned outside the database."""
import os
import secrets
import stat
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def init(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS provider_secrets(
        provider_id TEXT PRIMARY KEY, nonce BLOB NOT NULL, ciphertext BLOB NOT NULL)""")

def _key():
    path = os.environ.get("MOTES_VAULT_KEY_FILE")
    if not path:
        raise RuntimeError("vault master key not configured")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid != os.geteuid():
            raise RuntimeError("master key must be an owner-only regular file")
        key = os.read(fd, 33)
        if len(key) != 32:
            raise RuntimeError("master key must be 32 raw bytes")
        return key
    finally:
        os.close(fd)

def _aad(provider_id):
    if not isinstance(provider_id, str) or not 1 <= len(provider_id) <= 120:
        raise ValueError("invalid provider id")
    return ("motes-provider-v1:"+provider_id).encode()

def put(conn, provider_id, secret):
    aad = _aad(provider_id)
    if not isinstance(secret, str) or not 1 <= len(secret.encode()) <= 8192:
        raise ValueError("invalid credential")
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(_key()).encrypt(nonce,secret.encode(),aad)
    with conn:
        conn.execute("INSERT INTO provider_secrets VALUES(?,?,?) ON CONFLICT(provider_id) DO UPDATE SET nonce=excluded.nonce,ciphertext=excluded.ciphertext",(provider_id,nonce,cipher))

def get(conn, provider_id):
    aad = _aad(provider_id)
    row = conn.execute("SELECT nonce,ciphertext FROM provider_secrets WHERE provider_id=?",(provider_id,)).fetchone()
    if row is None:
        return None
    return AESGCM(_key()).decrypt(row[0],row[1],aad).decode()

def configured(conn, provider_id):
    return conn.execute("SELECT 1 FROM provider_secrets WHERE provider_id=?",(provider_id,)).fetchone() is not None

def remove(conn, provider_id):
    with conn:
        conn.execute("DELETE FROM provider_secrets WHERE provider_id=?",(provider_id,))

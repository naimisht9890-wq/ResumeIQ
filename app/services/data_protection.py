"""Encryption helpers for sensitive values persisted in the local job store."""

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken


_ENCRYPTED_PREFIX = "enc:"


def _cipher() -> Fernet:
    secret = os.getenv("RESUMEIQ_AUTH_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError(
            "RESUMEIQ_AUTH_SECRET must be configured with at least 32 characters."
        )
    key = hashlib.sha256(b"resumeiq-job-data-v1:" + secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_job_json(value: str) -> str:
    if value.startswith(_ENCRYPTED_PREFIX):
        return value
    token = _cipher().encrypt(value.encode("utf-8")).decode("ascii")
    return _ENCRYPTED_PREFIX + token


def decrypt_job_json(value: str) -> str:
    if not value.startswith(_ENCRYPTED_PREFIX):
        return value  # legacy plaintext row; migrated on store initialization
    try:
        return _cipher().decrypt(value[len(_ENCRYPTED_PREFIX):].encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError) as error:
        raise RuntimeError("Stored job data could not be decrypted.") from error

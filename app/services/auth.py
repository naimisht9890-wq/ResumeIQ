import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Generator
from uuid import uuid4

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.sqlite_database import database_path

try:
    from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
except ImportError:
    # Built-in pure standard library fallback for URLSafeTimedSerializer
    class BadSignature(Exception):
        pass

    class SignatureExpired(BadSignature):
        pass

    class URLSafeTimedSerializer:
        def __init__(self, secret_key: str, salt: str = "salt") -> None:
            self.secret_key = secret_key.encode("utf-8")
            self.salt = salt.encode("utf-8")

        def _get_key(self) -> bytes:
            return hashlib.sha256(self.secret_key + self.salt).digest()

        def dumps(self, obj: Any) -> str:
            payload_bytes = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            timestamp = int(time.time())
            ts_bytes = str(timestamp).encode("ascii")
            data = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")
            ts_b64 = base64.urlsafe_b64encode(ts_bytes).decode("ascii").rstrip("=")
            to_sign = f"{data}.{ts_b64}".encode("ascii")
            sig = hmac.new(self._get_key(), to_sign, hashlib.sha256).digest()
            sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
            return f"{data}.{ts_b64}.{sig_b64}"

        def loads(self, s: str, max_age: int | None = None) -> Any:
            parts = s.split(".")
            if len(parts) != 3:
                raise BadSignature("Malformed token format.")
            data_b64, ts_b64, sig_b64 = parts
            to_sign = f"{data_b64}.{ts_b64}".encode("ascii")
            expected_sig = hmac.new(self._get_key(), to_sign, hashlib.sha256).digest()
            expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
            if not hmac.compare_digest(sig_b64, expected_b64):
                raise BadSignature("Invalid signature.")

            # Padding helper
            def pad(b: str) -> str:
                return b + "=" * ((4 - len(b) % 4) % 4)

            try:
                ts_bytes = base64.urlsafe_b64decode(pad(ts_b64))
                timestamp = int(ts_bytes.decode("ascii"))
            except Exception as e:
                raise BadSignature("Invalid timestamp.") from e

            if max_age is not None and time.time() - timestamp > max_age:
                raise SignatureExpired("Token signature expired.")

            try:
                payload_json = base64.urlsafe_b64decode(pad(data_b64)).decode("utf-8")
                return json.loads(payload_json)
            except Exception as e:
                raise BadSignature("Invalid payload.") from e


ACCESS_TOKEN_TTL_SECONDS = 12 * 60 * 60
PASSWORD_HASH_N = 2**14
PASSWORD_HASH_R = 8
PASSWORD_HASH_P = 1
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    email: str


class DuplicateAccountError(ValueError):
    pass


@contextmanager
def _connection() -> Generator[sqlite3.Connection, None, None]:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def register_user(email: str, password: str) -> AuthenticatedUser:
    _serializer()
    normalized_email = email.strip().lower()
    if len(normalized_email) > 254 or not EMAIL_PATTERN.fullmatch(
        normalized_email
    ):
        raise ValueError("Enter a valid email address.")
    _validate_password(password)

    salt = secrets.token_bytes(16)
    password_hash = _hash_password(password, salt)
    user = AuthenticatedUser(str(uuid4()), normalized_email)

    try:
        with _connection() as connection:
            connection.execute(
                """
                INSERT INTO users (
                    user_id, email, password_salt, password_hash, created_at
                )
                VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                """,
                (
                    user.user_id,
                    user.email,
                    base64.urlsafe_b64encode(salt).decode("ascii"),
                    password_hash,
                ),
            )
    except sqlite3.IntegrityError as error:
        raise DuplicateAccountError(
            "An account with this email already exists."
        ) from error

    return user


def authenticate_user(email: str, password: str) -> AuthenticatedUser:
    _serializer()
    normalized_email = email.strip().lower()
    with _connection() as connection:
        row = connection.execute(
            """
            SELECT user_id, email, password_salt, password_hash
            FROM users
            WHERE email = ?
            """,
            (normalized_email,),
        ).fetchone()

    if row is None:
        raise ValueError("Email or password is incorrect.")

    salt = base64.urlsafe_b64decode(row["password_salt"])
    candidate = _hash_password(password, salt)
    if not hmac.compare_digest(candidate, row["password_hash"]):
        raise ValueError("Email or password is incorrect.")

    return AuthenticatedUser(row["user_id"], row["email"])


def delete_user_account(user_id: str) -> None:
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "DELETE FROM users WHERE user_id = ?",
            (user_id,),
        )
        jobs_table = connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type = 'table' AND name = 'jobs'
            """
        ).fetchone()
        if jobs_table is not None:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(jobs)")
            }
            if "user_id" in columns:
                connection.execute(
                    "DELETE FROM jobs WHERE user_id = ?",
                    (user_id,),
                )


def create_access_token(user: AuthenticatedUser) -> str:
    serializer = _serializer()
    return serializer.dumps(
        {"sub": user.user_id, "email": user.email},
    )


def _serializer() -> URLSafeTimedSerializer:
    secret = os.getenv("RESUMEIQ_AUTH_SECRET")
    if not secret or len(secret) < 32:
        raise RuntimeError(
            "RESUMEIQ_AUTH_SECRET must be configured with at least 32 characters."
        )
    return URLSafeTimedSerializer(secret, salt="resumeiq-auth-v1")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to use ResumeIQ.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = _serializer().loads(
            credentials.credentials,
            max_age=ACCESS_TOKEN_TTL_SECONDS,
        )
    except SignatureExpired as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except (BadSignature, RuntimeError, Exception) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    email = payload.get("email")
    if not isinstance(user_id, str) or not isinstance(email, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    with _connection() as connection:
        row = connection.execute(
            "SELECT user_id, email FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account no longer exists. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthenticatedUser(row["user_id"], row["email"])


def _validate_password(password: str) -> None:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long.")
    if len(password) > 128:
        raise ValueError("Password must be no more than 128 characters long.")
    if password.strip() != password:
        raise ValueError("Password cannot start or end with whitespace.")


def _hash_password(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_HASH_N,
        r=PASSWORD_HASH_R,
        p=PASSWORD_HASH_P,
        dklen=32,
    )
    return base64.urlsafe_b64encode(digest).decode("ascii")

"""Staff authentication, idle expiry and account/session lifecycle."""
from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from ..database import DatabaseError
from ..domain.staff_account import StaffAccount


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def token_hash(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


class SessionManager:
    def __init__(self, database, idle_minutes=30, clock=utc_now):
        if not 1 <= int(idle_minutes) <= 1440:
            raise ValueError("STAFF_SESSION_MINUTES must be between 1 and 1440.")
        self.database = database
        self.timeout = timedelta(minutes=int(idle_minutes))
        self.clock = clock
        self.hasher = PasswordHasher()
        # Unknown usernames still perform one password verification.
        self._dummy_hash = self.hasher.hash(secrets.token_urlsafe(32))

    @staticmethod
    def valid_token(token):
        return isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is not None

    def authenticate(self, username, password, previous_token=None):
        username = username.strip().lower()
        if not isinstance(password, str) or len(password) > 1024 or len(username) > 50:
            return None
        with self.database.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("SELECT * FROM staff_accounts WHERE username = %s FOR UPDATE",
                               (username,))
                row = cursor.fetchone()
                try:
                    self.hasher.verify(row["password_hash"] if row else self._dummy_hash, password)
                except (VerificationError, InvalidHashError):
                    return None
                if row is None or not row["is_active"]:
                    return None
                if row["role"] not in ("ManagementUser", "Administrator"):
                    return None
                if self.hasher.check_needs_rehash(row["password_hash"]):
                    cursor.execute("UPDATE staff_accounts SET password_hash = %s WHERE staff_id = %s",
                                   (self.hasher.hash(password), row["staff_id"]))
                if self.valid_token(previous_token):
                    cursor.execute("DELETE FROM staff_sessions WHERE token_hash = %s",
                                   (token_hash(previous_token),))
                now, token = self.clock(), secrets.token_urlsafe(32)
                cursor.execute(
                    "INSERT INTO staff_sessions "
                    "(staff_id, token_hash, created_at, last_seen_at, expires_at) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (row["staff_id"], token_hash(token), now, now, now + self.timeout))
                return StaffAccount.from_row(row), token

    def current_staff(self, token):
        if not self.valid_token(token):
            return None
        now = self.clock()
        with self.database.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(
                    "SELECT a.staff_id, a.username, a.full_name, a.role, a.is_active, "
                    "s.session_id, s.expires_at FROM staff_sessions AS s "
                    "JOIN staff_accounts AS a ON a.staff_id = s.staff_id "
                    "WHERE s.token_hash = %s FOR UPDATE", (token_hash(token),))
                row = cursor.fetchone()
                if row is None:
                    return None
                if (not row["is_active"] or row["expires_at"] <= now
                        or row["role"] not in ("ManagementUser", "Administrator")):
                    cursor.execute("DELETE FROM staff_sessions WHERE session_id = %s",
                                   (row["session_id"],))
                    return None
                cursor.execute(
                    "UPDATE staff_sessions SET last_seen_at = %s, expires_at = %s "
                    "WHERE session_id = %s", (now, now + self.timeout, row["session_id"]))
                return StaffAccount.from_row(row)

    def logout(self, token):
        if self.valid_token(token):
            self.database.execute("DELETE FROM staff_sessions WHERE token_hash = %s",
                                  (token_hash(token),))

    @staticmethod
    def validate_password(password):
        if not isinstance(password, str) or not 12 <= len(password) <= 128:
            raise ValueError("Use a password of 12 to 128 characters.")

    def create_account(self, username, full_name, password, role="ManagementUser"):
        username, full_name = username.strip().lower(), full_name.strip()
        if not re.fullmatch(r"[a-z0-9_.-]{3,50}", username):
            raise ValueError("Username must have 3-50 letters, digits, dots, underscores or hyphens.")
        if not 1 <= len(full_name) <= 100:
            raise ValueError("Full name must have 1-100 characters.")
        if role not in ("ManagementUser", "Administrator"):
            raise ValueError("Invalid staff role.")
        self.validate_password(password)
        try:
            with self.database.transaction() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO staff_accounts (username, full_name, password_hash, role) "
                        "VALUES (%s, %s, %s, %s)",
                        (username, full_name, self.hasher.hash(password), role))
                    return cursor.lastrowid
        except DatabaseError as exc:
            if exc.errno == 1062:
                raise ValueError("That username already exists.") from exc
            raise

    def update_credentials(self, username, *, password=None, is_active=None):
        """Operator-only CLI boundary: changes revoke every account session."""
        if password is None and is_active is None:
            raise ValueError("Supply a password or account status.")
        if password is not None:
            self.validate_password(password)
        with self.database.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("SELECT staff_id FROM staff_accounts WHERE username = %s FOR UPDATE",
                               (username.strip().lower(),))
                row = cursor.fetchone()
                if row is None:
                    raise ValueError("Staff account not found.")
                if password is not None:
                    cursor.execute("UPDATE staff_accounts SET password_hash = %s WHERE staff_id = %s",
                                   (self.hasher.hash(password), row["staff_id"]))
                if is_active is not None:
                    cursor.execute("UPDATE staff_accounts SET is_active = %s WHERE staff_id = %s",
                                   (int(bool(is_active)), row["staff_id"]))
                cursor.execute("DELETE FROM staff_sessions WHERE staff_id = %s", (row["staff_id"],))

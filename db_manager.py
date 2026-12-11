import sqlite3
import hashlib
import hmac
import os
import secrets
from contextlib import contextmanager

DB_PATH = "attendance_system.db"


# ===================== CONNECTION (SAFE + PRODUCTION) =====================

@contextmanager
def db_connection():
    """
    Safe SQLite connection:
    - WAL mode enabled
    - thread-safe
    - auto commit / rollback
    """
    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 30000")

    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("[DB ERROR]", e)
        raise
    finally:
        conn.close()


# ===================== LEGACY SUPPORT =====================

def get_connection():
    """Old code support (keep for compatibility)"""
    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


# ===================== PASSWORD HASH =====================

def hash_password(password):
    """Hash a password with salted PBKDF2-HMAC-SHA256."""
    iterations = 260_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    """Verify a password, including legacy unsalted SHA-256 hashes."""
    if not stored_hash:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            _, iterations, salt_hex, digest_hex = stored_hash.split("$", 3)
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
            )
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(digest.hex(), digest_hex)
    legacy = hashlib.sha256(password.encode()).hexdigest()
    return hmac.compare_digest(legacy, stored_hash)


def initial_admin_password():
    """Return the configured first-run admin password, or generate one."""
    configured = os.environ.get("ATTENDANCE_ADMIN_PASSWORD")
    if configured:
        return configured, False
    return secrets.token_urlsafe(12), True


# ===================== INIT DATABASE =====================

def create_database():
    with db_connection() as conn:
        cursor = conn.cursor()

        print("🔄 Initializing Database...")

        # ---------------- STUDENTS ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                enrollment TEXT PRIMARY KEY,
                name TEXT NOT NULL
            )
        ''')

        # ---------------- ATTENDANCE ----------------
        # status: 'Present' | 'Absent'
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                enrollment  TEXT    NOT NULL,
                name        TEXT    NOT NULL,
                date        TEXT    NOT NULL,
                time        TEXT    NOT NULL,
                status      TEXT    NOT NULL DEFAULT 'Present',
                UNIQUE(enrollment, date)
            )
        ''')

        # Add status column if upgrading from old DB (safe migration)
        try:
            cursor.execute("ALTER TABLE attendance ADD COLUMN status TEXT NOT NULL DEFAULT 'Present'")
            print("✅ Migrated: added 'status' column to attendance")
        except Exception:
            pass  # Column already exists — no problem

        # ---------------- CREDENTIALS ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS credentials (
                id       INTEGER PRIMARY KEY,
                username TEXT UNIQUE,
                password TEXT NOT NULL
            )
        ''')

        # ---------------- LEAVES ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS leaves (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                enrollment TEXT    NOT NULL,
                leave_date TEXT    NOT NULL,
                reason     TEXT,
                approved   INTEGER DEFAULT 1,
                UNIQUE(enrollment, leave_date)
            )
        ''')

        # ---------------- DEFAULT ADMIN ----------------
        cursor.execute("SELECT COUNT(*) FROM credentials")
        if cursor.fetchone()[0] == 0:
            password, generated = initial_admin_password()
            cursor.execute(
                "INSERT INTO credentials (username, password) VALUES (?, ?)",
                ("admin", hash_password(password))
            )
            if generated:
                print("✅ Admin created | user: admin")
                print(f"🔐 One-time generated password: {password}")
                print("   Save it now and change it after first login.")
            else:
                print("✅ Admin created from ATTENDANCE_ADMIN_PASSWORD")

    print("✅ Database ready (PRODUCTION MODE)")
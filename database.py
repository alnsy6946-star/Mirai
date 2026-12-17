import sqlite3
from contextlib import contextmanager
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = "remotelab.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # تفعيل الـ FOREIGN KEY في SQLite
    return conn


@contextmanager
def db():
 table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TA    """يفتح اتصال، يحفظ تلقائياً، ويرجع للخلف لو صار خطأ، ويسكر الاتصال دايماً."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _add_column_if_missing(conn, table, column, definition):
    cols = [row["name"] for row in conn.execute(f"PRAGM
ABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
              event TEXT NOT NULL,
                de                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS security_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
 
 tails TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                page TEXT NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )


        #         """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                filename TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)

        # ترقية قاعدة قديمة: إضافة user_id لجدول النتائج لو مو موجود
        _add_column_if_missing(conn, "quiz_results", "user_id", "INTEGER"
)فهارس لتسريع الاستعلامات
        conn.execute("CREATE INDEX IF NOT EXISTS idx_results_user ON quiz_results(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_visits_user ON visits(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_uploads_user ON uploads(user_id)")


def init_security_logs():
    # للتوافق مع الكود القديم فقط، تقدر تحذفها وتستدعي init_db() مباشرة
    init_db()


# ---------- المستخدمين ----------

def create_user(email, password):
    email = email.strip().lower()
    try:
        with db() as conn:
turn None


def get_user(            conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, generate_password_hash(password)),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def verify_user(email, password):
    email = email.strip().lower()
    with db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

    if user and check_password_hash(user["password_hash"], password):
        return user
    r
euser_id):
    with db() as conn:
        return conn.execute(
            "SELECT id, email, created_at FROM users WHERE id = ?", (user_id,)
        ).fetchone()


# ---------- نتائج الاختبارات ----------

def save_result(score, total, user_id=None):
    with db() as conn:
        conn.execute(
            "INSERT INTO quiz_results (user_id, score, total) VALUES (?, ?, ?)",
            (user_id, score, total),
        )


def get_results(user_id=None):
    with db() as conn:
        if user_id is None:
            return conn.execute(
                "SELECT * FROM quiz_results ORDER BY id DESC"
user_id, page, ip_addres            ).fetchall()
        return conn.execute(
            "SELECT * FROM quiz_results WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()


# ---------- السجلات ----------

def log_event(event, details=""):
    with db() as conn:
        conn.execute(
            "INSERT INTO security_logs (event, details) VALUES (?, ?)",
            (event, details),
        )


def get_security_logs(limit=100):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM security_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()


def log_visit
(s, user_agent):
    with db() as conn:
        conn.execute(
            """
            INSERT INTO visits (user_id, page, ip_address, user_agent)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, page, ip_address, user_agent),
        )


def log_upload(user_id, filename):
    with db() as conn:
        conn.execute(
            "INSERT INTO uploads (user_id, filename) VALUES (?, ?)",
            (user_id, filename),
        )

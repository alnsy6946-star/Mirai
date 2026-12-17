
import sqlite3

DATABASE = "remotelab.db"


def init_db():
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def save_result(score, total):
    connection = sqlite3.connect(DATABASE)

    connection.execute(
        "INSERT INTO quiz_results (score, total) VALUES (?, ?)",
        (score, total)
    )

    connection.commit()
    connection.close()


def get_results():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    results = connection.execute(
        "SELECT * FROM quiz_results ORDER BY id DESC"
    ).fetchall()

    connection.close()
    return results

def init_security_logs():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS security_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event TEXT NOT NULL,
            details TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()
init_security_logs()

def log_event(event, details=""):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO security_logs (event, details)
        VALUES (?, ?)
    """, (event, details))

    conn.commit()
    conn.close()


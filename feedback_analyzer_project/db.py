import sqlite3

DB_FILE = "feedback.db"


def init_db():
    """Create the feedback table the first time we run."""
    conn = sqlite3.connect(DB_FILE)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                review TEXT,
                label TEXT,
                score INTEGER,
                theme TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_report(records: list[dict]) -> int:
    """Save analyzed feedback records to the database and return row count."""
    init_db()
    rows = [
        (
            item.get("review"),
            item.get("label"),
            item.get("score"),
            item.get("theme"),
        )
        for item in records
    ]

    conn = sqlite3.connect(DB_FILE)
    try:
        conn.executemany(
            """
            INSERT INTO feedback (review, label, score, theme)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    finally:
        conn.close()

    return len(rows)


def get_history() -> list[dict]:
    """Return all saved feedback records, newest first."""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    try:
        rows = conn.execute(
            """
            SELECT id, review, label, score, theme
            FROM feedback
            ORDER BY id DESC
            """
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "ID": row[0],
            "Review": row[1],
            "Sentiment": (row[2] or "N/A").capitalize(),
            "Score": row[3],
            "Theme": row[4] or "N/A",
        }
        for row in rows
    ]


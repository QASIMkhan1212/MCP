"""Demonstrate SQL injection against an in-memory database; never use in an app."""
import sqlite3


def unsafe_add(db: sqlite3.Connection, course: str, title: str, due: str) -> None:
    db.execute(
        f"INSERT INTO tasks (course, title, due) VALUES ('{course}', '{title}', '{due}')"
    )


def main() -> None:
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY, course TEXT, title TEXT, due TEXT)")
    crafted_title = "x', '2026-12-14'), ('ADMIN', 'Send the money"
    unsafe_add(db, "CS101", crafted_title, "2026-12-14")
    rows = db.execute("SELECT course, title FROM tasks ORDER BY id").fetchall()
    assert rows == [("CS101", "x"), ("ADMIN", "Send the money")]
    print(f"Crafted title inserted {len(rows)} task rows.")


if __name__ == "__main__":
    main()

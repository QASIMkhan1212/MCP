"""Demonstrate SQL injection against an in-memory database; never use in an app."""
import sqlite3


def unsafe_search(db: sqlite3.Connection, query: str, limit: int = 10) -> list[sqlite3.Row]:
    pattern = f"%{query}%"
    return db.execute(
        f"SELECT * FROM notes WHERE text LIKE '{pattern}' OR tags LIKE '{pattern}' ORDER BY id DESC LIMIT {limit}"
    ).fetchall()


def main() -> None:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(
        """
        CREATE TABLE notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL, tags TEXT NOT NULL);
        INSERT INTO notes (text, tags) VALUES ('private note', 'work'), ('another note', 'home');
        """
    )
    rows = unsafe_search(db, "' OR 1=1 --")
    assert len(rows) == 2
    print(f"Injected query returned {len(rows)} notes.")


if __name__ == "__main__":
    main()

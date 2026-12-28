"""Plain SQLite code for the library. Nothing in this file knows about MCP."""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DATABASE_PATH = Path(__file__).parent / "library.db"
LOAN_DAYS = 14

SCHEMA = """
CREATE TABLE books (
    id      INTEGER PRIMARY KEY,
    title   TEXT NOT NULL,
    author  TEXT NOT NULL,
    topic   TEXT NOT NULL,
    year    INTEGER NOT NULL,
    summary TEXT NOT NULL
);

CREATE TABLE loans (
    id          INTEGER PRIMARY KEY,
    book_id     INTEGER NOT NULL REFERENCES books (id),
    member_name TEXT NOT NULL,
    borrowed_on TEXT NOT NULL,
    due_on      TEXT NOT NULL,
    returned_on TEXT  -- empty (NULL) means the book is still out
);
"""

# Every book, plus the due date of its open loan. An open loan is one that
# hasn't been returned. If a book has no open loan, due_on is NULL.
BOOKS_WITH_DUE_DATE = """
SELECT books.*, loans.due_on
FROM books
LEFT JOIN loans ON loans.book_id = books.id AND loans.returned_on IS NULL
"""


class BookNotFound(Exception):
    """No book has this id."""


class BookAlreadyBorrowed(Exception):
    """The book is out. due_on says when it should be back."""

    def __init__(self, title: str, due_on: str):
        super().__init__(f"{title} is out until {due_on}")
        self.title = title
        self.due_on = due_on


def connect(path: Path | str = DATABASE_PATH) -> sqlite3.Connection:
    """Open the database. Fails if the file doesn't exist yet (run seed.py)."""
    if not Path(path).exists():
        raise FileNotFoundError(f"{path} doesn't exist. Run: python seed.py")
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row  # lets us write row["title"], not row[1]
    connection.execute("PRAGMA foreign_keys = ON")  # SQLite leaves this off
    return connection


def search_books(
    connection: sqlite3.Connection,
    query: str | None = None,
    topic: str | None = None,
    available_only: bool = False,
    limit: int = 10,
) -> list[dict]:
    """Find books. Filters that aren't given are skipped."""
    conditions = []
    values = []

    if query:
        conditions.append("(title LIKE ? OR author LIKE ? OR summary LIKE ?)")
        values += [f"%{query}%"] * 3
    if topic:
        conditions.append("topic = ?")
        values.append(topic)
    if available_only:
        conditions.append("loans.id IS NULL")

    sql = BOOKS_WITH_DUE_DATE
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY title LIMIT ?"
    values.append(limit)

    rows = connection.execute(sql, values).fetchall()
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "available": row["due_on"] is None,
        }
        for row in rows
    ]


def get_book(connection: sqlite3.Connection, book_id: int) -> dict:
    """Return everything about one book."""
    row = connection.execute(
        BOOKS_WITH_DUE_DATE + " WHERE books.id = ?", (book_id,)
    ).fetchone()
    if row is None:
        raise BookNotFound(f"No book with id {book_id}")
    return {**dict(row), "available": row["due_on"] is None}


def borrow_book(
    connection: sqlite3.Connection, book_id: int, member_name: str
) -> dict:
    """Lend a book to someone and return the loan."""
    book = get_book(connection, book_id)
    if not book["available"]:
        raise BookAlreadyBorrowed(book["title"], book["due_on"])

    today = date.today()
    due_on = (today + timedelta(days=LOAN_DAYS)).isoformat()
    with connection:  # saves the change, or undoes it if something fails
        connection.execute(
            "INSERT INTO loans (book_id, member_name, borrowed_on, due_on)"
            " VALUES (?, ?, ?, ?)",
            (book_id, member_name, today.isoformat(), due_on),
        )
    return {"title": book["title"], "member_name": member_name, "due_on": due_on}

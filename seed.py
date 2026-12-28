"""Create library.db with fake data. Run it again to start over.

The books are real. The members and loans are made up.
"""

import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from database import DATABASE_PATH, LOAN_DAYS, SCHEMA

# id, title, author, topic, year of the first edition, summary
BOOKS = [
    (1, "Designing Data-Intensive Applications", "Martin Kleppmann", "databases", 2017,
     "How databases and distributed systems store, copy and process data, and the trade-offs."),
    (2, "Database Internals", "Alex Petrov", "databases", 2019,
     "How storage engines and distributed databases work on the inside."),
    (3, "SQL Antipatterns", "Bill Karwin", "databases", 2010,
     "Common mistakes in table design and queries, and what to do instead."),
    (4, "The Pragmatic Programmer", "Andrew Hunt and David Thomas", "code design", 1999,
     "Practical habits for writing software that is easy to change."),
    (5, "Refactoring", "Martin Fowler", "code design", 1999,
     "Improving existing code in small, safe steps without changing what it does."),
    (6, "A Philosophy of Software Design", "John Ousterhout", "code design", 2018,
     "Fighting complexity with simple interfaces that hide a lot of work."),
    (7, "Code Complete", "Steve McConnell", "code design", 1993,
     "A broad handbook on writing good code, from naming to testing."),
    (8, "Working Effectively with Legacy Code", "Michael Feathers", "code design", 2004,
     "How to get old, untested code under test so you can change it safely."),
    (9, "Domain-Driven Design", "Eric Evans", "architecture", 2003,
     "Building software around the language and rules of the business."),
    (10, "Building Microservices", "Sam Newman", "architecture", 2015,
     "Splitting a system into small services, and the costs of doing so."),
    (11, "Release It!", "Michael Nygard", "reliability", 2007,
     "Designing software that survives real traffic and failures in production."),
    (12, "Site Reliability Engineering", "Betsy Beyer and others", "reliability", 2016,
     "How Google runs large systems: monitoring, error budgets and incidents."),
    (13, "The Mythical Man-Month", "Frederick Brooks", "teams", 1975,
     "Why adding people to a late software project makes it later."),
    (14, "Accelerate", "Nicole Forsgren, Jez Humble and Gene Kim", "teams", 2018,
     "Research on what makes software teams deliver quickly and safely."),
    (15, "Team Topologies", "Matthew Skelton and Manuel Pais", "teams", 2019,
     "Organizing teams so that software can flow without constant handoffs."),
]

# id, name. The ids start at 101 so they don't get mixed up with book ids.
MEMBERS = [
    (101, "Priya"),
    (102, "Marcus"),
    (103, "Elena"),
    (104, "Tom"),
    (105, "Diego"),
]

# book_id, member_id, borrowed how many days ago, returned how many days ago
# (None means the book is still out)
LOANS = [
    (1, 101, 5, None),
    (5, 102, 12, None),
    (12, 103, 20, None),  # overdue: loans last 14 days
    (4, 101, 40, 30),
    (1, 104, 60, 48),
]


def seed(path: Path | str = DATABASE_PATH) -> None:
    """Delete the old database file, if there is one, and build a new one."""
    Path(path).unlink(missing_ok=True)
    today = date.today()

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(SCHEMA)
        connection.executemany("INSERT INTO books VALUES (?, ?, ?, ?, ?, ?)", BOOKS)
        connection.executemany("INSERT INTO members VALUES (?, ?)", MEMBERS)
        for book_id, member_id, borrowed_days_ago, returned_days_ago in LOANS:
            borrowed_on = today - timedelta(days=borrowed_days_ago)
            due_on = borrowed_on + timedelta(days=LOAN_DAYS)
            returned_on = None
            if returned_days_ago is not None:
                returned_on = (today - timedelta(days=returned_days_ago)).isoformat()
            connection.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_on, due_on, returned_on)"
                " VALUES (?, ?, ?, ?, ?)",
                (book_id, member_id, borrowed_on.isoformat(), due_on.isoformat(), returned_on),
            )


if __name__ == "__main__":
    seed()
    print(
        f"Created {DATABASE_PATH.name} with {len(BOOKS)} books, "
        f"{len(MEMBERS)} members and {len(LOANS)} loans."
    )

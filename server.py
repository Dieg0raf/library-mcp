"""The MCP server: describes the library's functions so an AI model can call them.

The model never sees this code. It sees each tool's name, description (the
docstring) and parameters, so those are written for the model to read.

Don't use print() here. Over stdio, the app talks to this program through its
standard output, so anything printed would get mixed into that conversation.
"""

import os
from contextlib import closing
from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import Field

import database
from database import DATABASE_PATH

mcp = MCPServer("library")

# Lists the allowed topics, so the model picks one instead of guessing.
Topic = Literal["databases", "code design", "architecture", "reliability", "teams"]

# Annotations tell the app how a tool behaves. They are hints, not protection.
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
CHANGES_DATA = ToolAnnotations(
    read_only_hint=False,
    destructive_hint=False,  # adds or closes a loan; never deletes one
    idempotent_hint=False,  # a second identical call fails
    open_world_hint=False,  # it only touches our own database
)


@mcp.tool(annotations=READ_ONLY)
def search_books(
    query: Annotated[
        str | None,
        Field(description="A word or phrase to find in the title, author or summary."),
    ] = None,
    topic: Annotated[Topic | None, Field(description="Only books on this topic.")] = None,
    available_only: Annotated[
        bool, Field(description="True to leave out books that are already borrowed.")
    ] = False,
    limit: Annotated[int, Field(ge=1, le=50, description="Most books to return.")] = 10,
) -> dict[str, Any]:
    """Find software engineering books in the library.

    Returns a short list with each book's id, title, author and whether it's
    available. Use get_book with an id for the summary and due date.
    """
    with closing(database.connect(DATABASE_PATH)) as connection:
        books = database.search_books(connection, query, topic, available_only, limit)
    if not books:
        return {"books": [], "hint": "No matches. Try one shorter word, or remove a filter."}
    return {"books": books}


@mcp.tool(annotations=READ_ONLY)
def get_book(
    book_id: Annotated[int, Field(description="The book's id, from search_books.")],
) -> dict[str, Any]:
    """Get one book's full details: summary, topic, year and, if it's out, its due date."""
    with closing(database.connect(DATABASE_PATH)) as connection:
        try:
            return database.get_book(connection, book_id)
        except database.BookNotFound:
            raise ToolError(book_not_found_message(book_id))


@mcp.tool(annotations=CHANGES_DATA)
def borrow_book(
    book_id: Annotated[int, Field(description="The book's id, from search_books.")],
    member_id: Annotated[
        int, Field(description="The borrower's member id. Ask the user; don't guess.")
    ],
) -> dict[str, Any]:
    """Lend an available book to a member for 14 days. Returns the due date."""
    with closing(database.connect(DATABASE_PATH)) as connection:
        try:
            return database.borrow_book(connection, book_id, member_id)
        except database.BookNotFound:
            raise ToolError(book_not_found_message(book_id))
        except database.MemberNotFound:
            # Doesn't say the member is missing, so ids are harder to guess.
            raise ToolError("Couldn't lend this book. Check the member id with the user.")
        except database.BookAlreadyBorrowed as error:
            raise ToolError(
                f"{error.title} is already borrowed. It's due back {error.due_on}. "
                "Use search_books with available_only to find another."
            )


@mcp.tool(annotations=CHANGES_DATA)
def return_book(
    book_id: Annotated[int, Field(description="The book's id, from search_books.")],
    member_id: Annotated[
        int,
        Field(description="The id of the member who borrowed it. Ask the user; don't guess."),
    ],
) -> dict[str, Any]:
    """Return a borrowed book to the library.

    Needs the book's id and the id of the member who borrowed it.
    """
    with closing(database.connect(DATABASE_PATH)) as connection:
        try:
            return database.return_book(connection, book_id, member_id)
        except database.BookNotFound:
            raise ToolError(book_not_found_message(book_id))
        except database.LoanNotFound:
            # Doesn't say which id is wrong, so nobody can learn who has the book.
            raise ToolError(
                "No open loan matches that book and member. Check both ids with the user."
            )


def book_not_found_message(book_id: int) -> str:
    return f"No book with id {book_id}. Use search_books to find valid ids."


def run_over_http() -> None:
    """Listen on port 8000, so apps connect to http://localhost:8000/mcp."""
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",  # accept connections from outside the container
        port=8000,
        # Only answer requests addressed to this computer. This stops a web page
        # from reaching the server through a made-up domain name.
        transport_security=TransportSecuritySettings(
            allowed_hosts=["localhost:*", "127.0.0.1:*"],
        ),
    )


if __name__ == "__main__":
    if os.environ.get("LIBRARY_TRANSPORT") == "http":
        run_over_http()  # you start it, and apps connect to it
    else:
        mcp.run()  # stdio: the app starts it and talks over standard input and output

"""Calls the tools through a real MCP client, the way an app would.

Each test gets its own temporary database, so library.db is never touched.
"""

import pytest
from mcp import Client

import server
from seed import seed


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    seed(path)
    monkeypatch.setattr(server, "DATABASE_PATH", path)
    async with Client(server.mcp) as connected_client:
        yield connected_client


pytestmark = pytest.mark.anyio


async def test_lists_all_tools(client):
    result = await client.list_tools()
    assert [tool.name for tool in result.tools] == [
        "search_books",
        "get_book",
        "borrow_book",
        "return_book",
    ]


async def test_search_finds_available_books_on_a_topic(client):
    result = await client.call_tool(
        "search_books", {"topic": "databases", "available_only": True}
    )
    titles = [book["title"] for book in result.structured_content["books"]]
    assert titles == ["Database Internals", "SQL Antipatterns"]


async def test_search_with_no_matches_gives_a_hint(client):
    result = await client.call_tool("search_books", {"query": "gardening"})
    assert not result.is_error
    assert result.structured_content["books"] == []
    assert "Try one shorter word" in result.structured_content["hint"]


async def test_missing_book_tells_the_model_what_to_do(client):
    result = await client.call_tool("get_book", {"book_id": 99})
    assert result.is_error
    assert "Use search_books to find valid ids" in result.content[0].text


async def test_borrowing_makes_the_book_unavailable(client):
    result = await client.call_tool("borrow_book", {"book_id": 2, "member_id": 105})
    assert not result.is_error

    book = await client.call_tool("get_book", {"book_id": 2})
    assert book.structured_content["available"] is False
    assert book.structured_content["due_on"] == result.structured_content["due_on"]


async def test_cannot_borrow_a_book_that_is_out(client):
    result = await client.call_tool("borrow_book", {"book_id": 1, "member_id": 105})
    assert result.is_error
    assert "already borrowed" in result.content[0].text


async def test_borrowing_with_an_unknown_member_gives_a_generic_error(client):
    result = await client.call_tool("borrow_book", {"book_id": 2, "member_id": 999})
    assert result.is_error
    assert "Couldn't lend this book" in result.content[0].text

    book = await client.call_tool("get_book", {"book_id": 2})
    assert book.structured_content["available"] is True


async def test_returning_a_book_makes_it_available(client):
    result = await client.call_tool("return_book", {"book_id": 1, "member_id": 101})
    assert result.structured_content == {
        "success": True,
        "title": "Designing Data-Intensive Applications",
    }

    book = await client.call_tool("get_book", {"book_id": 1})
    assert book.structured_content["available"] is True


@pytest.mark.parametrize(
    ("book_id", "member_id"),
    [
        (1, 102),  # a real member, but someone else has the book
        (1, 999),  # no such member
        (4, 101),  # this member already returned it
    ],
)
async def test_every_failed_return_gives_the_same_error(client, book_id, member_id):
    result = await client.call_tool(
        "return_book", {"book_id": book_id, "member_id": member_id}
    )
    assert result.is_error
    assert "No open loan matches that book and member" in result.content[0].text

    # Priya (101) still has book 1.
    book = await client.call_tool("get_book", {"book_id": 1})
    assert book.structured_content["available"] is False

# library-mcp

A small MCP server built to learn how MCP works. It's a pretend library of software engineering books. The books are real; the members and loans are made up.

## Set up

```sh
python3 -m venv .venv
source .venv/bin/activate
python seed.py
```

Run `python seed.py` again any time to reset the data.

## Files

| File | Its job |
|---|---|
| `database.py` | Plain SQLite queries. Knows nothing about MCP. |
| `seed.py` | Creates `library.db` with the fake data. |

## Progress

- [x] Phase 1: fake database
- [ ] Phase 2: MCP server and tests
- [ ] Phase 3: connect it to Claude Code
- [ ] Phase 4: run it in Docker over HTTP
- [ ] Phase 5: add a `return_book` tool

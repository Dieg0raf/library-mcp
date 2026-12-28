# library-mcp

A small MCP server built to learn how MCP works. It's a pretend library of software engineering books. The books are real; the members and loans are made up.

## Set up

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed.py
```

Run `python seed.py` again any time to reset the data.

## Try the tools by hand

The MCP Inspector is a web page for calling tools with no AI involved. It needs Node.

```sh
npx @modelcontextprotocol/inspector .venv/bin/python server.py
```

## Connect it to Claude Code

Run this inside the project folder. It adds the server to your own Claude settings, for this folder only.

```sh
claude mcp add --scope local library -- "$PWD/.venv/bin/python" "$PWD/server.py"
claude mcp get library
```

The second command should say `Connected`. Then start `claude` in this folder and ask: "Is there a book on databases I can borrow?"

To undo it, run `claude mcp remove library -s local`.

## Run the tests

```sh
python -m pytest
```

## Files

| File | Its job |
|---|---|
| `database.py` | Plain SQLite queries. Knows nothing about MCP. |
| `seed.py` | Creates `library.db` with the fake data. |
| `server.py` | The MCP part: describes three tools and passes calls to `database.py`. |
| `test_server.py` | Calls the tools the way an app would. |

## Progress

- [x] Phase 1: fake database
- [x] Phase 2: MCP server and tests
- [x] Phase 3: connect it to Claude Code
- [ ] Phase 4: run it in Docker over HTTP
- [ ] Phase 5: add a `return_book` tool

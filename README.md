# Support Agent

A conversational, tool-using support agent for a fictional online store. It looks up orders, changes the shipping address on unshipped orders (the only write), and files tickets for humans for everything else.

**Status:** early development. The FastAPI app boots and creates the PostgreSQL tables. The agent, tools, and evals are not built yet. See [`project_checklist.md`](project_checklist.md) for the plan and progress.

## Stack

- Python 3.14, managed with [uv](https://docs.astral.sh/uv/)
- FastAPI (served by uvicorn)
- SQLModel + PostgreSQL (tables created on startup)
- PydanticAI (agent framework)

## Run with Docker

```bash
docker compose up --build
```

The API is at http://localhost:8000 and the interactive docs at http://localhost:8000/docs.

`./src` and `./main.py` are mounted into the container, so code edits reload the server. Database data is kept in the `pgdata` volume. Rebuild (`--build`) after changing `pyproject.toml` or `uv.lock`.

## Run locally

```bash
uv sync
docker compose up -d db   # PostgreSQL on localhost:5433
uv run uvicorn main:app --reload
```

Set `DATABASE_URL` (`postgresql+psycopg://user:password@host:port/dbname`) to use a different database.

`uv run python -m src.sql_client` **drops all tables** in that database and recreates them.

## Project layout

```
main.py                    FastAPI app; creates DB tables on startup
src/sql_client.py          PostgreSQL engine, table creation, session helper
src/models/                SQLModel table definitions
support_agent_policy.md    Agent policy (versioned, rule IDs like ADDR-3)
project_checklist.md       Build plan and progress
Dockerfile, compose.yaml   Container setup
```

## Policy

What the agent may and may not do is defined in [`support_agent_policy.md`](support_agent_policy.md). Every rule has a stable ID, and the same ID is meant to appear in the agent's instructions, the tool code that enforces it, and the eval dataset that tests it. The business values in it (time windows, thresholds, country lists) are placeholders for now.

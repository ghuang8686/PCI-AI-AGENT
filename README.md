# AI Agent × PostgreSQL via MCP — POC Documentation

A proof-of-concept showing how a **Copilot Studio AI agent** can understand natural language,
generate SQL queries, and retrieve live data from a **PostgreSQL database** through a custom
**MCP (Model Context Protocol) server**.

---

## 1. Architecture

```
User (natural language)
        │
        ▼
┌─────────────────────┐
│   Copilot Studio    │  Microsoft AI agent platform
│   (AI Agent)        │  Understands intent, decides which tools to call
└─────────┬───────────┘
          │  HTTPS (Streamable HTTP / MCP protocol)
          │  POST https://<tunnel-url>/
          ▼
┌─────────────────────┐
│  Cloudflare Tunnel  │  Temporary HTTPS bridge (POC only)
│  trycloudflare.com  │  Forwards traffic to localhost
└─────────┬───────────┘
          │  HTTP  localhost:8000
          ▼
┌─────────────────────┐
│    MCP Server       │  Python — mcp + uvicorn
│    server.py        │  Exposes 3 tools:
│                     │    • list_tables()
│                     │    • describe_table(table_name)
│                     │    • query_database(sql)
└─────────┬───────────┘
          │  TCP  localhost:5432
          ▼
┌─────────────────────┐
│    PostgreSQL 18    │  Running inside a Podman container
│    (poc_db)         │  Tables: users, orders
└─────────────────────┘
```

### How a query flows end-to-end

1. User types: *"Show me completed orders and who placed them"*
2. Copilot Studio calls `list_tables()` → learns the schema exists
3. Copilot Studio calls `describe_table("orders")` and `describe_table("users")` → gets column names
4. Copilot Studio generates SQL and calls `query_database("SELECT u.name, o.amount FROM orders o JOIN users u ON ...")`
5. MCP server runs the query against PostgreSQL and returns JSON rows
6. Copilot Studio formats the result in natural language for the user

### Why MCP?

MCP (Model Context Protocol) is an open standard by Anthropic/Microsoft that lets AI models
call external tools in a structured, discoverable way. Instead of hardcoding SQL logic into
the agent's prompt, you expose clean tool definitions and the model figures out when and how
to call them. This makes the system modular — you can swap the database, add new tools, or
reuse the server with a different AI agent with minimal changes.

---

## 2. Prerequisites

### On your Mac

| Tool | Purpose | Install |
|------|---------|---------|
| **Podman** | Runs PostgreSQL in a container | Should already be installed |
| **Python 3.11+** | Runs the MCP server | `brew install python` |
| **cloudflared** | Exposes local server to internet (POC only) | `brew install cloudflare/cloudflare/cloudflared` |

> **Note on cloudflared tap trust:** You may need to run `brew trust cloudflare/cloudflare` first.

### Python packages

```
mcp
psycopg2-binary
uvicorn
starlette
```

All installed inside a virtual environment at `.venv/`.

### Accounts / Access

| Requirement | Notes |
|-------------|-------|
| **Copilot Studio** access | Needs a Microsoft 365 licence with Copilot Studio enabled |
| No Docker Hub account needed | Image pulled with `--tls-verify=false` if behind corporate proxy |

---

## 3. Initial Setup (first time)

### Step 1 — Clone / open the project

```bash
cd /path/to/MCP_Devlopment
```

### Step 2 — Create the Python virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install mcp psycopg2-binary uvicorn starlette
```

### Step 3 — Pull the PostgreSQL image

> If you are behind a corporate proxy that blocks Docker Hub, add `--tls-verify=false`.

```bash
podman pull --tls-verify=false postgres:latest
```

### Step 4 — Start the PostgreSQL container

```bash
podman run -d \
  --name postgres-poc \
  -e POSTGRES_PASSWORD=testpass \
  -e POSTGRES_DB=poc_db \
  -p 5432:5432 \
  postgres:latest
```

Wait ~5 seconds, then verify:

```bash
podman logs postgres-poc | tail -5
# Should end with: database system is ready to accept connections
```

### Step 5 — Create sample tables and data

```bash
cat init.sql | podman exec -i postgres-poc psql -U postgres -d poc_db
```

Verify:

```bash
podman exec -i postgres-poc psql -U postgres -d poc_db -c "SELECT * FROM users;"
```

Expected output:
```
 id |     name      |        email        |         created_at
----+---------------+---------------------+----------------------------
  1 | Alice Johnson | alice@example.com   | ...
  2 | Bob Smith     | bob@example.com     | ...
  3 | Charlie Brown | charlie@example.com | ...
```

### Step 6 — Start the MCP server

```bash
.venv/bin/python server.py
# INFO: Uvicorn running on http://0.0.0.0:8000
```

### Step 7 — Start the Cloudflare tunnel

Open a **second terminal**:

```bash
cloudflared tunnel --url http://localhost:8000
```

Look for the output line:
```
Your quick Tunnel has been created! Visit it at:
https://some-random-words.trycloudflare.com
```

Copy this URL — you will need it in Copilot Studio.

> **Important:** This URL changes every time you restart cloudflared. Update it in Copilot Studio when it changes.

### Step 8 — Connect to Copilot Studio

1. Go to https://www.microsoft.com/en-us/microsoft-copilot/microsoft-copilot-studio
2. Open or create an agent
3. Go to **Tools** → **+ Add tool** → **Model Context Protocol**
4. Fill in:
   - **Server name:** PostgreSQL MCP Server (or any label)
   - **Server description:** Connect to PostgreSQL and query data
   - **Server URL:** `https://some-random-words.trycloudflare.com`
   - **Authentication:** None
5. Click **Create**, then navigate to **Tools** tab
6. You should see three tools listed: `list_tables`, `describe_table`, `query_database`
7. Enable the tools with the toggle, then **Save**

### Step 9 — Test it

In the Copilot Studio **Test** panel, try:

- *"What tables are in the database?"*
- *"Show me all completed orders"*
- *"Who placed the most orders?"*
- *"Show me any 5 rows in table users"*

---

## 4. How to Launch Next Time

Every time you restart your laptop, run these three commands in order:

```bash
# Terminal 1 — Start PostgreSQL
podman start postgres-poc

# Terminal 2 — Start MCP server
cd /path/to/MCP_Devlopment
.venv/bin/python server.py

# Terminal 3 — Start the tunnel (new URL each time!)
cloudflared tunnel --url http://localhost:8000
```

Then update the Server URL in Copilot Studio with the new cloudflare URL.

To stop everything:

```bash
# Ctrl+C in Terminal 2 and Terminal 3
podman stop postgres-poc
```

---

## 5. MCP Tools Reference

### `list_tables()`

Returns a list of all table names in the `public` schema.

**Example response:**
```json
["users", "orders"]
```

---

### `describe_table(table_name: str)`

Returns column names and their data types for a given table.

**Example call:** `describe_table("orders")`

**Example response:**
```json
{
  "table": "orders",
  "columns": {
    "id": "integer",
    "user_id": "integer",
    "amount": "numeric",
    "status": "character varying",
    "created_at": "timestamp without time zone"
  }
}
```

---

### `query_database(sql: str)`

Executes a read-only `SELECT` query and returns rows as JSON.

**Security note:** Only `SELECT` statements are accepted. `INSERT`, `UPDATE`, `DELETE`, `DROP`, etc. are rejected.

**Example call:** `query_database("SELECT * FROM users LIMIT 3")`

**Example response:**
```json
[
  {"id": 1, "name": "Alice Johnson", "email": "alice@example.com", ...},
  {"id": 2, "name": "Bob Smith", "email": "bob@example.com", ...}
]
```

---

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `podman pull` TLS error | Corporate proxy intercepting HTTPS | Add `--tls-verify=false` |
| Port 5432 already in use | Another PostgreSQL running | `podman stop postgres-poc && podman start postgres-poc` |
| `POST / 404` in server logs | Wrong transport mounted | Make sure `server.py` uses `streamable_http_path="/"` |
| Tools not showing in Copilot Studio | Old cloudflare URL | Restart cloudflared and update URL in Copilot Studio |
| "Connector request failed" | SSE vs Streamable HTTP mismatch | Copilot Studio uses **Streamable HTTP** (`POST /`), not SSE |
| Container gone after reboot | Podman container stopped | `podman start postgres-poc` (data is preserved) |

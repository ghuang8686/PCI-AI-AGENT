import json
import logging
import re
import psycopg2
from mcp.server.mcpserver import MCPServer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import uvicorn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

server = MCPServer("postgres-agent")

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "poc_db",
    "user": "postgres",
    "password": "testpass",
}

# Keep this allowlist small and explicit. Add new tables here as you grow.
ALLOWED_TABLES = {
    "insurance_quotes", "insurance_policies", "insurance_customers"
}

FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "VACUUM",
    "ANALYZE",
}


def _extract_referenced_tables(sql: str) -> set[str]:
    """Extract table names from FROM/JOIN clauses for allowlist checks."""
    # Supports optional schema prefix, quoted identifiers, and aliases.
    pattern = r'\b(?:FROM|JOIN)\s+((?:"?[a-zA-Z_][a-zA-Z0-9_]*"?\.)?"?[a-zA-Z_][a-zA-Z0-9_]*"?)'
    matches = re.findall(pattern, sql, flags=re.IGNORECASE)
    tables: set[str] = set()
    for token in matches:
        # Keep only the table part if schema-qualified.
        table_part = token.split(".")[-1]
        table_name = table_part.replace('"', '').lower()
        tables.add(table_name)
    return tables


def validate_sql(sql: str) -> None:
    """Lightweight deterministic evaluator for SQL safety."""
    statement = sql.strip()
    if not statement:
        raise ValueError("SQL query cannot be empty")

    # Allow one optional trailing semicolon, but no stacked statements.
    if ";" in statement.rstrip(";"):
        raise ValueError("Only a single SQL statement is allowed")

    upper_sql = statement.upper()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        raise ValueError("Only read-only SELECT queries are allowed")

    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(rf"\\b{keyword}\\b", upper_sql):
            raise ValueError(f"Forbidden SQL keyword detected: {keyword}")

    referenced_tables = _extract_referenced_tables(statement)
    if not referenced_tables:
        raise ValueError("Query must reference at least one allowed table")

    disallowed_tables = sorted(t for t in referenced_tables if t not in ALLOWED_TABLES)
    if disallowed_tables:
        raise ValueError(
            "Disallowed table(s): " + ", ".join(disallowed_tables)
        )

def get_db():
    """Get a PostgreSQL connection."""
    return psycopg2.connect(**DB_CONFIG)

@server.tool()
async def list_tables() -> list[str]:
    """List all tables in the database."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
    """)
    tables = [row[0] for row in cur.fetchall()]
    conn.close()
    return tables

@server.tool()
async def describe_table(table_name: str) -> dict:
    """Describe columns and types for a table."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT column_name, data_type FROM information_schema.columns
        WHERE table_name = %s AND table_schema = 'public'
    """, (table_name,))
    columns = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    if not columns:
        raise ValueError(f"Table '{table_name}' not found")
    return {"table": table_name, "columns": columns}

@server.tool()
async def query_database(sql: str) -> list[dict]:
    """Execute a read-only SQL SELECT query."""
    validate_sql(sql)
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(sql)
        cols = [desc[0] for desc in cur.description]
        results = [dict(zip(cols, row)) for row in cur.fetchall()]
        conn.close()
        return results
    except Exception as e:
        conn.close()
        raise ValueError(f"Query failed: {str(e)}")

if __name__ == "__main__":
    # Copilot Studio uses Streamable HTTP transport and POSTs to the root URL path
    app = server.streamable_http_app(streamable_http_path="/", host="0.0.0.0")

    class LogMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            logger.info(f">>> {request.method} {request.url.path} | Origin: {request.headers.get('origin', '-')} | UA: {request.headers.get('user-agent', '-')[:60]}")
            response = await call_next(request)
            logger.info(f"<<< {response.status_code}")
            return response

    app.add_middleware(LogMiddleware)
    uvicorn.run(app, host="0.0.0.0", port=8000)

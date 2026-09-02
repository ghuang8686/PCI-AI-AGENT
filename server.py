import logging
import re
from google.cloud import bigquery
from mcp.server.mcpserver import MCPServer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import uvicorn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

server = MCPServer("bigquery-agent")

BQ_PROJECT = "pci-prod-pds"
BQ_DATASET = "PCI_AI_AGENT"

# Uses Application Default Credentials (run: gcloud auth application-default login)
bq_client = bigquery.Client(project=BQ_PROJECT)

# Keep these allowlists small and explicit. Add assets here as you grow.
ALLOWED_TABLES = {
    "insurance_quotes", "insurance_policies", "insurance_customers"
}

ALLOWED_TABLE_FUNCTIONS = {
    "fn_renewal_waterfall"
}

ALLOWED_SQL_ASSETS = ALLOWED_TABLES | ALLOWED_TABLE_FUNCTIONS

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
    # Handles plain names and backtick-quoted BigQuery names (project.dataset.table)
    pattern = r'\b(?:FROM|JOIN)\s+`?(?:[a-zA-Z0-9_-]+\.)?(?:[a-zA-Z0-9_]+\.)?([a-zA-Z0-9_]+)`?'
    matches = re.findall(pattern, sql, flags=re.IGNORECASE)
    return {m.lower() for m in matches}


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
        if re.search(rf"\b{keyword}\b", upper_sql):
            raise ValueError(f"Forbidden SQL keyword detected: {keyword}")

    referenced_tables = _extract_referenced_tables(statement)
    if not referenced_tables:
        raise ValueError("Query must reference at least one allowed table")

    disallowed_tables = sorted(t for t in referenced_tables if t not in ALLOWED_SQL_ASSETS)
    if disallowed_tables:
        raise ValueError(
            "Disallowed table(s): " + ", ".join(disallowed_tables)
        )

@server.tool()
async def list_tables() -> list[str]:
    """List all available tables."""
    return sorted(ALLOWED_TABLES)

@server.tool()
async def describe_table(table_name: str) -> dict:
    """Describe columns and types for a table."""
    if table_name.lower() not in ALLOWED_TABLES:
        raise ValueError(f"Table '{table_name}' not found")
    table_ref = f"{BQ_PROJECT}.{BQ_DATASET}.{table_name}"
    table = bq_client.get_table(table_ref)
    columns = {field.name: field.field_type for field in table.schema}
    return {"table": table_name, "columns": columns}

@server.tool()
async def query_database(sql: str) -> list[dict]:
    """Execute a read-only SQL SELECT query against BigQuery."""
    validate_sql(sql)
    try:
        # Default dataset lets the AI use unqualified table names like `insurance_quotes`
        job_config = bigquery.QueryJobConfig(
            default_dataset=f"{BQ_PROJECT}.{BQ_DATASET}"
        )
        results = [dict(row) for row in bq_client.query(sql, job_config=job_config).result()]
        return results
    except Exception as e:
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

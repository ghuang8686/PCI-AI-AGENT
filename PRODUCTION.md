# Production Roadmap

This document outlines what needs to change to move from the local POC to a production-grade deployment.

---

## Current POC vs Production

| Concern | POC (now) | Production (target) |
|---------|-----------|---------------------|
| **Database** | PostgreSQL in Podman on laptop | Azure Database for PostgreSQL – Flexible Server |
| **MCP server hosting** | Python script on laptop | Azure Container Apps (auto-scaled, always-on) |
| **Public URL** | Cloudflare quick tunnel (changes every restart) | Permanent custom domain with HTTPS |
| **Authentication** | None | OAuth 2.0 (Entra ID) or API key |
| **Database credentials** | Hardcoded in `server.py` | Azure Key Vault |
| **Network** | Open to internet via tunnel | Private VNet, allow only Copilot Studio IPs |
| **Observability** | `print()` logs in terminal | Azure Monitor / Application Insights |
| **CI/CD** | Manual (`python server.py`) | GitHub Actions → Azure Container Registry → Container Apps |

---

## ⚠️ Critical Prerequisite: VPC SC & Network Whitelisting

**Status**: ⛔ **Blocking** – Must resolve before Phase 2 deployment to Azure

If your GCP BigQuery has a **VPC Service Controls (VPC SC) perimeter** enforced, only whitelisted IP addresses can access the data. OAuth 2.0 authentication alone will NOT bypass VPC SC network policies.

### The Problem

VPC SC operates independently of authentication:
- ✅ OAuth 2.0 proves "you are who you say you are"
- ❌ VPC SC enforces "you must come from an approved network"

Even with valid per-user Google credentials, your MCP server's requests will be blocked if its IP isn't whitelisted.

### Action Required (Do This First)

**Contact your GCP & security team with:**

```
We're deploying an MCP server to query BigQuery. Our VPC SC perimeter currently blocks external access.

Development phase:
  - Local server IP: [YOUR_LOCAL_IP]  (e.g., from `curl ifconfig.me`)
  
Production phase (Azure Container Apps):
  - We'll provide the outbound IP range once infrastructure is ready
  - Typical Azure Container Apps uses shared IP pools; exact range TBD
  
What's the procedure to:
  a) Whitelist our server's IP address(es) in the VPC SC perimeter?
  b) Or set up private connectivity (e.g., Private Endpoint to BigQuery)?
```

### Solutions (in priority order)

| Solution | Effort | Pros | Cons |
|----------|--------|------|------|
| **Whitelist MCP server IP** | Low | Simple, works immediately | Requires security team coordination |
| **Private Endpoint** (Azure VNet → BigQuery) | Medium | More secure, no public IPs exposed | Requires networking team, may need Google support |
| **Workload Identity Federation** | Medium | Per-workload credentials, no OAuth token exchange | Loses per-user audit trail; less governance value |

### Do NOT Proceed to Phase 2 Without This

Deploying to Azure Container Apps without VPC SC clearance means:
- BigQuery queries will fail with `PermissionDenied: 403 Project X is not accessible via VPC SC policy`
- All integration testing will be blocked
- You'll have to tear down and redeploy once whitelisting is approved

**Recommended timeline:** Get IP whitelisting approved NOW (1–2 week lead time) while you work through Phase 1.

---

## Phase 1 — Harden the POC (low effort, high value)

These can be done before deploying to Azure, even in the local environment.

### 1.1 Move credentials to environment variables

**Current (`server.py`):**
```python
DB_CONFIG = {
    "host": "localhost",
    "password": "testpass",  # ← hardcoded, never do this in production
    ...
}
```

**Fix:**
```python
import os

DB_CONFIG = {
    "host":     os.environ["DB_HOST"],
    "port":     int(os.environ.get("DB_PORT", 5432)),
    "database": os.environ["DB_NAME"],
    "user":     os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
}
```

Create a `.env` file (never commit this to Git):
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=poc_db
DB_USER=postgres
DB_PASSWORD=testpass
```

Add a `.gitignore`:
```
.env
.venv/
__pycache__/
```

Load it with `python-dotenv`:
```bash
pip install python-dotenv
```

```python
from dotenv import load_dotenv
load_dotenv()
```

### 1.2 Add a connection pool

Opening a new `psycopg2` connection per tool call is fine for a POC but slow under load.
Use `psycopg2.pool.ThreadedConnectionPool` or swap to `asyncpg` for async connections.

```python
from psycopg2 import pool

connection_pool = pool.ThreadedConnectionPool(
    minconn=1, maxconn=10, **DB_CONFIG
)

def get_db():
    return connection_pool.getconn()

def release_db(conn):
    connection_pool.putconn(conn)
```

### 1.3 Limit SQL query scope

Currently the agent can query any table it discovers. For production, restrict which tables
are visible to the agent:

```python
ALLOWED_TABLES = {"users", "orders"}  # allowlist

@server.tool()
async def list_tables() -> list[str]:
    """List all allowed tables."""
    return list(ALLOWED_TABLES)
```

This prevents accidental exposure of sensitive tables (audit logs, config tables, etc.).

---

## Phase 2 — Deploy to Azure & Migrate to BigQuery (medium effort)

**Prerequisite:** VPC SC whitelisting must be approved (see Critical Prerequisite section above)

### 2.0 BigQuery setup

When ready to migrate from PostgreSQL to BigQuery:

```python
# Update server.py to use BigQuery instead of psycopg2
from google.cloud import bigquery

client = bigquery.Client()

# Update tools to query BigQuery datasets instead of tables
@server.tool()
async def query_database(sql: str) -> list[dict]:
    """Execute a read-only SQL SELECT query against BigQuery."""
    validate_sql(sql)
    query_job = client.query(sql)
    results = [dict(row) for row in query_job.result()]
    return results
```

Install the BigQuery client:
```bash
pip install google-cloud-bigquery
```

The MCP server will use the authenticated user's Google credentials (via OAuth 2.0) to query BigQuery with per-user IAM permissions. This satisfies governance requirements.

### 2.1 Azure Database for PostgreSQL (Optional: skip if using BigQuery only)

If you're keeping PostgreSQL alongside BigQuery for cached/denormalized data:

1. Create a **Flexible Server** in the Azure Portal (or via Azure CLI)
2. Enable **Microsoft Entra authentication** so no password is needed
3. Migrate your schema:
   ```bash
   psql "postgresql://adminuser@myserver.postgres.database.azure.com/poc_db?sslmode=require" \
     -f init.sql
   ```

### 2.2 Containerise the MCP server

Create a `Dockerfile`:
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

EXPOSE 8000
CMD ["python", "server.py"]
```

Create `requirements.txt`:
```
mcp
psycopg2-binary
uvicorn
starlette
python-dotenv
google-cloud-bigquery  # For BigQuery migration (Phase 2+)
```

Build and test locally:
```bash
podman build -t mcp-postgres-server .
podman run -p 8000:8000 --env-file .env mcp-postgres-server
```

### 2.3 Push to Azure Container Registry

```bash
az acr create --name myregistry --resource-group myRG --sku Basic
az acr login --name myregistry
podman tag mcp-postgres-server myregistry.azurecr.io/mcp-postgres-server:latest
podman push myregistry.azurecr.io/mcp-postgres-server:latest
```

### 2.4 Deploy to Azure Container Apps

```bash
az containerapp create \
  --name mcp-postgres-server \
  --resource-group myRG \
  --environment myEnvironment \
  --image myregistry.azurecr.io/mcp-postgres-server:latest \
  --target-port 8000 \
  --ingress external \
  --env-vars DB_HOST=secretref:db-host DB_PASSWORD=secretref:db-password
```

Container Apps gives you:
- A permanent HTTPS URL (no more Cloudflare tunnel)
- Auto-scaling (scale to zero when idle = minimal cost)
- Built-in TLS termination
- Managed identity support (no passwords in env vars)

---

## Phase 3 — Security hardening (before going live)

### 3.1 Add authentication to the MCP server

Update Copilot Studio to use **API key** authentication:

```python
from starlette.middleware.base import BaseHTTPMiddleware

API_KEY = os.environ["MCP_API_KEY"]

class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        key = request.headers.get("X-API-Key")
        if key != API_KEY:
            from starlette.responses import JSONResponse
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return await call_next(request)

app.add_middleware(APIKeyMiddleware)
```

In Copilot Studio, set **Authentication: API key** and provide the same key.

### 3.2 Use Managed Identity for database access

Instead of a username/password, assign a **system-assigned managed identity** to the
Container App and grant it `db_datareader` role on PostgreSQL. No credentials to rotate or leak.

### 3.3 Network isolation

- Put Container Apps and PostgreSQL in the same **Azure Virtual Network**
- Restrict PostgreSQL firewall to only allow the Container App subnet
- Remove public internet access to PostgreSQL entirely

### 3.4 Query safety improvements

Add a maximum row limit to prevent runaway queries:

```python
@server.tool()
async def query_database(sql: str) -> list[dict]:
    """Execute a read-only SQL SELECT query (max 500 rows)."""
    if not sql.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed")
    
    # Wrap in a subquery to enforce row limit
    safe_sql = f"SELECT * FROM ({sql}) AS _q LIMIT 500"
    ...
```

---

## Phase 4 — Production readiness

### Monitoring

Add structured logging and connect to **Azure Application Insights**:
```bash
pip install azure-monitor-opentelemetry
```

### CI/CD pipeline (GitHub Actions example)

```yaml
# .github/workflows/deploy.yml
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: azure/login@v1
      - name: Build and push
        run: |
          az acr build --registry myregistry --image mcp-postgres-server:${{ github.sha }} .
      - name: Deploy
        run: |
          az containerapp update --name mcp-postgres-server \
            --resource-group myRG \
            --image myregistry.azurecr.io/mcp-postgres-server:${{ github.sha }}
```

### Cost estimate (Azure, small scale)

| Service | SKU | Estimated monthly cost |
|---------|-----|------------------------|
| Azure Database for PostgreSQL Flexible | Burstable B1ms | ~$15/month |
| Azure Container Apps | Scale-to-zero | ~$0–5/month (pay per request) |
| Azure Container Registry | Basic | ~$5/month |
| **Total** | | **~$20–25/month** |

---

## Summary timeline

```
⚠️ ASAP:      Get VPC SC whitelisting approved by security team (blocking dependency)
Week 1 (done ✅):  Local POC — Podman + Python MCP + Copilot Studio
Week 2:            Phase 1 — Harden: env vars, .gitignore, allowlists
Week 3-4:          Phase 2 — Deploy to Azure Container Apps + BigQuery migration
Week 5:            Phase 3 — Auth, managed identity, network isolation
Week 6+:           Phase 4 — CI/CD, monitoring, production launch
```

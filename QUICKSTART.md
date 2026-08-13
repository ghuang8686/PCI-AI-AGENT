# Quick Start — Daily Cheat Sheet

Use this every time you want to run the POC. Full details in [README.md](README.md).

---

## Start everything

```bash
# 1. Start PostgreSQL container (data is preserved between restarts)
podman start postgres-poc

# 2. Start MCP server  (in a dedicated terminal — keep it open)
cd ~/Documents/MCP_Devlopment
.venv/bin/python server.py

# 3. Start Cloudflare tunnel  (in another terminal — keep it open)
cloudflared tunnel --url http://localhost:8000
```

Copy the `https://xxxx.trycloudflare.com` URL from step 3.

---

## Update Copilot Studio with the new URL

The tunnel URL **changes every restart**.

1. Copilot Studio → your agent → **Tools**
2. Click the PostgreSQL MCP Server → **Details**
3. Update **Server URL** → **Save**

---

## Test a query

In the Copilot Studio **Test** panel:
> *"Show me all completed orders and who placed them"*

---

## Stop everything

```bash
# Ctrl+C  in the server terminal
# Ctrl+C  in the cloudflared terminal

podman stop postgres-poc
```

---

## Verify things are running

```bash
# Is PostgreSQL up?
podman ps | grep postgres-poc

# Is the MCP server listening?
lsof -i :8000 | grep LISTEN

# Is the tunnel running?
ps aux | grep cloudflared | grep -v grep

# Quick MCP health check
curl -s -X POST http://localhost:8000/ \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' \
  | grep serverInfo
```

Expected: `"name":"postgres-agent"`

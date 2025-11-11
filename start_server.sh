#!/bin/bash
# MCP Server startup wrapper with debugging

# Log to a file for debugging
exec 2>/tmp/mcp-gcp-log-explorer-debug.log

echo "=== MCP Server Starting ===" >&2
echo "Date: $(date)" >&2
echo "Working directory: $(pwd)" >&2
echo "Python: $(/Users/keshavram/PycharmProjects/gcp-log-explorer-mcp/.venv/bin/python --version)" >&2
echo "GCP_PROJECT_ID: $GCP_PROJECT_ID" >&2
echo "========================" >&2

# Start the server
cd /Users/keshavram/PycharmProjects/gcp-log-explorer-mcp
exec .venv/bin/python -m src.server

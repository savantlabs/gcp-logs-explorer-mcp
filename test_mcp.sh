#!/bin/bash
# Test MCP server stdio communication

cd /Users/keshavram/PycharmProjects/gcp-log-explorer-mcp

export GCP_PROJECT_ID="savant-dev"

# Send an initialize request to the MCP server
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' | \
.venv/bin/python -m src.server 2>&1 | head -20

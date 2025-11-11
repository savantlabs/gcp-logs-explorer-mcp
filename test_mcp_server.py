#!/usr/bin/env python3
"""
Test script for GCP Log Explorer MCP Server.
This verifies that the server can initialize and communicate properly.
"""

import asyncio
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from src.server import GCPLogExplorerMCP
from src.auth.service_account_manager import ServiceAccountManager
from src.logging_client.client import GCPLoggingClient
from src.tools.log_tools import LogTools


async def run_tests():
    """Run comprehensive tests"""
    print("=" * 60)
    print("GCP Log Explorer MCP Server - Test Suite")
    print("=" * 60)

    # Test 1: Module imports
    print("\n[1/5] Testing module imports...")
    try:
        print("  ✓ All modules imported successfully")
    except Exception as e:
        print(f"  ✗ Import failed: {e}")
        return False

    # Test 2: Service Account Manager
    print("\n[2/5] Testing ServiceAccountManager...")
    try:
        manager = ServiceAccountManager("test-project")
        creds = manager.get_credentials()
        if creds:
            print(f"  ✓ Authentication successful")
            sa_email = manager.get_service_account_email()
            if sa_email:
                print(f"  ✓ Service account: {sa_email}")
        else:
            print("  ℹ No credentials configured (expected for fresh install)")
    except Exception as e:
        print(f"  ℹ No credentials: {str(e)[:100]}")
        print("  → This is expected if you haven't configured credentials yet")

    # Test 3: Server initialization
    print("\n[3/5] Testing MCP server initialization...")
    try:
        server = GCPLogExplorerMCP()
        print(f"  ✓ Server initialized")
        print(f"    - Project ID: {server.project_id}")
        print(f"    - Authenticated: {server.initialized}")

        if not server.initialized:
            print(f"    - Init error: {server.init_error}")
            print("  → Server will show helpful setup instructions to users")
    except Exception as e:
        print(f"  ✗ Server initialization failed: {e}")
        return False

    # Test 4: Tool availability
    print("\n[4/5] Testing tool availability...")
    try:
        if server.initialized and server.log_tools:
            tools = server.log_tools.get_tools()
            print(f"  ✓ {len(tools)} tools available:")
            for tool in tools:
                print(f"    - {tool.name}")
        else:
            print("  ℹ Tools not loaded (authentication required)")
            print("  → Single 'get_status' tool available for troubleshooting")
    except Exception as e:
        print(f"  ✗ Tool loading failed: {e}")
        return False

    # Test 5: Tool execution
    print("\n[5/5] Testing tool execution...")
    try:
        result = await server._get_status()
        if result:
            print("  ✓ get_status tool executed successfully")
            status_text = result[0].text
            # Show first 200 chars of status
            preview = status_text.split('\n')[:3]
            for line in preview:
                print(f"    {line}")
    except Exception as e:
        print(f"  ✗ Tool execution failed: {e}")
        return False

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    if server.initialized:
        print("✓ All tests passed! Server is ready to use.")
        print(f"\nConfigured with:")
        print(f"  - Project: {server.project_id}")
        if server.auth_manager:
            sa = server.auth_manager.get_service_account_email()
            if sa:
                print(f"  - Service Account: {sa}")
        print(f"  - Available Tools: {len(server.log_tools.get_tools())}")
    else:
        print("⚠ Server initialized but not authenticated")
        print("\nTo complete setup:")
        print("  1. Create a service account in Google Cloud Console")
        print("  2. Download the JSON key file")
        print("  3. Set GOOGLE_APPLICATION_CREDENTIALS in .env")
        print("  4. Or run: gcloud auth application-default login")
        print("\nSee README.md for detailed setup instructions")

    print("\n" + "=" * 60)
    return True


if __name__ == "__main__":
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)

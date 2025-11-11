"""
Main MCP server implementation for Google Cloud Logs Explorer.
Provides tools for querying and exploring GCP logs via Claude Code.
"""

import asyncio
import logging
import os
from typing import List, Optional
from dotenv import load_dotenv

from mcp.server import Server, InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ServerCapabilities

from .auth.service_account_manager import ServiceAccountManager
from .logging_client.client import GCPLoggingClient
from .tools.log_tools import LogTools

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GCPLogExplorerMCP:
    """Main MCP server for GCP Log Explorer"""

    def __init__(self):
        """Initialize the MCP server"""
        self.server = Server("gcp-log-explorer-mcp")
        self.auth_manager: Optional[ServiceAccountManager] = None
        self.logging_client: Optional[GCPLoggingClient] = None
        self.log_tools: Optional[LogTools] = None
        self.initialized = False
        self.init_error: Optional[str] = None

        # Get configuration from environment
        self.project_id = os.getenv('GCP_PROJECT_ID')

        # Register handlers
        self._setup_handlers()

        # Try to initialize on startup
        self._initialize()

    def _initialize(self):
        """Initialize authentication and clients"""
        try:
            # Validate configuration
            if not self.project_id:
                self.init_error = "GCP_PROJECT_ID not set in environment variables"
                logger.error(self.init_error)
                return

            logger.info(f"Initializing GCP Log Explorer for project: {self.project_id}")

            # Initialize service account manager
            self.auth_manager = ServiceAccountManager(project_id=self.project_id)

            # Get credentials
            credentials = self.auth_manager.get_credentials()

            if not credentials:
                self.init_error = "Failed to obtain valid credentials"
                logger.error(self.init_error)
                return

            # Log service account info if available
            sa_email = self.auth_manager.get_service_account_email()
            if sa_email:
                logger.info(f"Authenticated as service account: {sa_email}")

            # Initialize logging client
            self.logging_client = GCPLoggingClient(
                project_id=self.project_id,
                credentials=credentials
            )

            # Initialize tools
            self.log_tools = LogTools(self.logging_client)

            self.initialized = True
            logger.info("Successfully initialized GCP Log Explorer MCP")

        except Exception as e:
            self.init_error = str(e)
            logger.error(f"Initialization failed: {e}")
            logger.error(
                "Please ensure one of the following is set:\n"
                "1. GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json\n"
                "2. GOOGLE_SERVICE_ACCOUNT_JSON='{{...}}'\n"
                "3. Or run: gcloud auth application-default login"
            )

    def _setup_handlers(self):
        """Set up MCP server handlers"""

        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List all available tools"""
            if not self.initialized:
                # Return status tool if not initialized
                return [
                    Tool(
                        name="get_status",
                        description="Get authentication and initialization status",
                        inputSchema={
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    )
                ]

            # Return all log tools if initialized
            tools = self.log_tools.get_tools()

            # Add status tool
            tools.append(
                Tool(
                    name="get_status",
                    description="Get current authentication and connection status",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                )
            )

            return tools

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> List[TextContent]:
            """Execute a tool"""

            # Handle status tool
            if name == "get_status":
                return await self._get_status()

            # Check if initialized for other tools
            if not self.initialized:
                error_msg = "MCP server not initialized."
                if self.init_error:
                    error_msg += f"\n\nError: {self.init_error}"
                error_msg += "\n\nPlease ensure credentials are configured. Run 'get_status' for details."

                return [TextContent(type="text", text=error_msg)]

            # Execute log tools
            return await self.log_tools.execute_tool(name, arguments)

    async def _get_status(self) -> List[TextContent]:
        """Get authentication and initialization status"""
        if self.initialized and self.auth_manager:
            sa_email = self.auth_manager.get_service_account_email()

            status = f"✓ Connected to Google Cloud Logging\n\n"
            status += f"Project: {self.project_id}\n"

            if sa_email:
                status += f"Service Account: {sa_email}\n"

            status += f"\nAvailable tools: {len(self.log_tools.get_tools())}"

            return [TextContent(type="text", text=status)]
        else:
            error_msg = "✗ Not initialized\n\n"

            if self.init_error:
                error_msg += f"Error: {self.init_error}\n\n"

            error_msg += "Setup instructions:\n\n"
            error_msg += "1. Set GCP_PROJECT_ID in .env file\n"
            error_msg += "2. Configure credentials using ONE of these methods:\n\n"
            error_msg += "   Method 1 (Recommended): Service account key file\n"
            error_msg += "   → Set GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json\n\n"
            error_msg += "   Method 2: JSON string in environment\n"
            error_msg += "   → Set GOOGLE_SERVICE_ACCOUNT_JSON='{{...}}'\n\n"
            error_msg += "   Method 3: Application Default Credentials\n"
            error_msg += "   → Run: gcloud auth application-default login\n\n"
            error_msg += "3. Ensure the service account has these IAM roles:\n"
            error_msg += "   - roles/logging.viewer (read logs)\n"
            error_msg += "   - roles/logging.admin (full access)\n\n"
            error_msg += "4. Restart the MCP server"

            return [TextContent(type="text", text=error_msg)]

    async def run(self):
        """Run the MCP server"""
        logger.info("Starting GCP Log Explorer MCP Server...")

        # Use stdio transport
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="gcp-log-explorer-mcp",
                    server_version="0.1.0",
                    capabilities=ServerCapabilities(
                        tools={}
                    )
                )
            )


async def main():
    """Main entry point"""
    server = GCPLogExplorerMCP()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())

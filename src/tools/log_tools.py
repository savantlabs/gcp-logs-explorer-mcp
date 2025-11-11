"""
MCP Tools for Google Cloud Logging.
Defines tools that can be called by Claude Code to interact with logs.
"""

import json
import logging
from typing import List, Optional
from datetime import datetime, timedelta

from mcp.types import Tool, TextContent

from ..logging_client.client import GCPLoggingClient

logger = logging.getLogger(__name__)


class LogTools:
    """MCP Tools for log exploration"""

    def __init__(self, logging_client: GCPLoggingClient):
        """
        Initialize log tools.

        Args:
            logging_client: GCP Logging client instance
        """
        self.client = logging_client

    def get_tools(self) -> List[Tool]:
        """
        Get list of available MCP tools.

        Returns:
            List of Tool definitions
        """
        return [
            Tool(
                name="list_logs",
                description="List all available logs in the Google Cloud project. Returns log names that can be used in queries.",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="query_logs",
                description="Query logs using Cloud Logging filter syntax. Supports advanced filtering with timestamp, severity, resource type, and custom expressions.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "filter": {
                            "type": "string",
                            "description": "Cloud Logging filter expression (e.g., 'severity=\"ERROR\" AND timestamp>\"2024-01-01T00:00:00Z\"')"
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": 100
                        },
                        "order_by": {
                            "type": "string",
                            "description": "Sort order (e.g., 'timestamp desc')",
                            "default": "timestamp desc"
                        }
                    },
                    "required": ["filter"]
                }
            ),
            Tool(
                name="query_logs_by_time_range",
                description="Query logs within a specific time range with optional filters. Useful for investigating issues during a specific period.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hours_ago": {
                            "type": "integer",
                            "description": "How many hours back to search (default: 1)",
                            "default": 1
                        },
                        "log_name": {
                            "type": "string",
                            "description": "Filter by specific log name (optional)"
                        },
                        "severity": {
                            "type": "string",
                            "description": "Filter by severity level: DEBUG, INFO, NOTICE, WARNING, ERROR, CRITICAL, ALERT, EMERGENCY",
                            "enum": ["DEBUG", "INFO", "NOTICE", "WARNING", "ERROR", "CRITICAL", "ALERT", "EMERGENCY"]
                        },
                        "resource_type": {
                            "type": "string",
                            "description": "Filter by resource type (e.g., 'k8s_container', 'gce_instance')"
                        },
                        "additional_filters": {
                            "type": "string",
                            "description": "Additional filter expressions in Cloud Logging syntax"
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results",
                            "default": 100
                        }
                    },
                    "required": ["hours_ago"]
                }
            ),
            Tool(
                name="search_logs_by_text",
                description="Search logs by text content. Searches in both text and JSON payloads.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "search_text": {
                            "type": "string",
                            "description": "Text to search for in log entries"
                        },
                        "hours_ago": {
                            "type": "integer",
                            "description": "How many hours back to search (default: 24)",
                            "default": 24
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results",
                            "default": 100
                        }
                    },
                    "required": ["search_text"]
                }
            ),
            Tool(
                name="get_resource_types",
                description="Get list of resource types that have logged recently. Useful for understanding what services are logging.",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="get_log_severity_distribution",
                description="Get distribution of log severity levels over a time range. Useful for understanding error rates and patterns.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hours_ago": {
                            "type": "integer",
                            "description": "How many hours back to analyze (default: 24)",
                            "default": 24
                        }
                    },
                    "required": []
                }
            ),
            Tool(
                name="get_log_metrics",
                description="List log-based metrics defined in the project. These are custom metrics derived from log entries.",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="get_recent_errors",
                description="Get recent ERROR and CRITICAL level logs. Quick way to see what's broken.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hours_ago": {
                            "type": "integer",
                            "description": "How many hours back to search (default: 1)",
                            "default": 1
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results",
                            "default": 50
                        }
                    },
                    "required": []
                }
            )
        ]

    async def execute_tool(self, name: str, arguments: dict) -> List[TextContent]:
        """
        Execute a tool by name.

        Args:
            name: Tool name
            arguments: Tool arguments

        Returns:
            List of text content results
        """
        try:
            if name == "list_logs":
                return await self._list_logs()
            elif name == "query_logs":
                return await self._query_logs(arguments)
            elif name == "query_logs_by_time_range":
                return await self._query_logs_by_time_range(arguments)
            elif name == "search_logs_by_text":
                return await self._search_logs_by_text(arguments)
            elif name == "get_resource_types":
                return await self._get_resource_types()
            elif name == "get_log_severity_distribution":
                return await self._get_log_severity_distribution(arguments)
            elif name == "get_log_metrics":
                return await self._get_log_metrics()
            elif name == "get_recent_errors":
                return await self._get_recent_errors(arguments)
            else:
                return [TextContent(type="text", text=f"Unknown tool: {name}")]

        except Exception as e:
            logger.error(f"Error executing tool {name}: {e}")
            return [TextContent(type="text", text=f"Error: {str(e)}")]

    async def _list_logs(self) -> List[TextContent]:
        """List all logs"""
        logs = self.client.list_logs()
        result = f"Found {len(logs)} logs:\n\n"
        result += "\n".join([f"- {log}" for log in logs[:50]])

        if len(logs) > 50:
            result += f"\n\n... and {len(logs) - 50} more"

        return [TextContent(type="text", text=result)]

    async def _query_logs(self, args: dict) -> List[TextContent]:
        """Query logs with filter"""
        filter_str = args["filter"]
        max_results = args.get("max_results", 100)
        order_by = args.get("order_by", "timestamp desc")

        logs = self.client.query_logs(filter_str, max_results, order_by)

        result = f"Found {len(logs)} log entries:\n\n"
        result += json.dumps(logs, indent=2, default=str)

        return [TextContent(type="text", text=result)]

    async def _query_logs_by_time_range(self, args: dict) -> List[TextContent]:
        """Query logs by time range"""
        hours_ago = args.get("hours_ago", 1)
        start_time = datetime.now() - timedelta(hours=hours_ago)

        logs = self.client.query_logs_by_time_range(
            start_time=start_time,
            log_name=args.get("log_name"),
            severity=args.get("severity"),
            resource_type=args.get("resource_type"),
            additional_filters=args.get("additional_filters"),
            max_results=args.get("max_results", 100)
        )

        result = f"Found {len(logs)} log entries from last {hours_ago} hour(s):\n\n"
        result += json.dumps(logs, indent=2, default=str)

        return [TextContent(type="text", text=result)]

    async def _search_logs_by_text(self, args: dict) -> List[TextContent]:
        """Search logs by text"""
        search_text = args["search_text"]
        hours_ago = args.get("hours_ago", 24)
        start_time = datetime.now() - timedelta(hours=hours_ago)

        logs = self.client.search_logs_by_text(
            search_text=search_text,
            start_time=start_time,
            max_results=args.get("max_results", 100)
        )

        result = f"Found {len(logs)} log entries containing '{search_text}':\n\n"
        result += json.dumps(logs, indent=2, default=str)

        return [TextContent(type="text", text=result)]

    async def _get_resource_types(self) -> List[TextContent]:
        """Get resource types"""
        resource_types = self.client.get_resource_types()

        result = f"Found {len(resource_types)} resource types:\n\n"
        result += "\n".join([f"- {rt}" for rt in resource_types])

        return [TextContent(type="text", text=result)]

    async def _get_log_severity_distribution(self, args: dict) -> List[TextContent]:
        """Get severity distribution"""
        hours_ago = args.get("hours_ago", 24)
        start_time = datetime.now() - timedelta(hours=hours_ago)

        distribution = self.client.get_log_severity_distribution(start_time)

        result = f"Log severity distribution (last {hours_ago} hours):\n\n"
        for severity, count in sorted(distribution.items(), key=lambda x: x[1], reverse=True):
            result += f"- {severity}: {count}\n"

        return [TextContent(type="text", text=result)]

    async def _get_log_metrics(self) -> List[TextContent]:
        """Get log metrics"""
        metrics = self.client.get_log_metrics()

        result = f"Found {len(metrics)} log-based metrics:\n\n"
        result += json.dumps(metrics, indent=2)

        return [TextContent(type="text", text=result)]

    async def _get_recent_errors(self, args: dict) -> List[TextContent]:
        """Get recent errors"""
        hours_ago = args.get("hours_ago", 1)
        start_time = datetime.now() - timedelta(hours=hours_ago)

        # Query for ERROR and CRITICAL logs
        filter_str = f'timestamp >= "{start_time.isoformat()}Z" AND (severity="ERROR" OR severity="CRITICAL")'
        logs = self.client.query_logs(filter_str, max_results=args.get("max_results", 50))

        result = f"Found {len(logs)} error/critical logs from last {hours_ago} hour(s):\n\n"
        result += json.dumps(logs, indent=2, default=str)

        return [TextContent(type="text", text=result)]

"""
Google Cloud Logging Client wrapper.
Provides methods to interact with Cloud Logging API.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from google.cloud import logging as cloud_logging
from google.cloud.logging_v2 import Client as LoggingClient
from google.cloud.logging_v2.services.logging_service_v2 import LoggingServiceV2Client
from google.cloud.logging_v2.entries import StructEntry, ProtobufEntry, TextEntry
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)


class GCPLoggingClient:
    """Wrapper for Google Cloud Logging API"""

    def __init__(self, project_id: str, credentials: Credentials):
        """
        Initialize GCP Logging Client.

        Args:
            project_id: Google Cloud project ID
            credentials: OAuth credentials
        """
        self.project_id = project_id
        self.credentials = credentials
        self.client = LoggingClient(project=project_id, credentials=credentials)
        self.logging_service = LoggingServiceV2Client(credentials=credentials)

    def list_logs(self, resource_names: Optional[List[str]] = None) -> List[str]:
        """
        List available logs in the project.

        Args:
            resource_names: Optional list of resource names to filter

        Returns:
            List of log names
        """
        try:
            parent = f"projects/{self.project_id}"

            if resource_names:
                log_names = []
                for resource in resource_names:
                    logs = self.logging_service.list_logs(parent=resource)
                    log_names.extend([log for log in logs])
            else:
                logs = self.logging_service.list_logs(parent=parent)
                log_names = [log for log in logs]

            logger.info(f"Found {len(log_names)} logs")
            return log_names

        except Exception as e:
            logger.error(f"Error listing logs: {e}")
            raise

    def query_logs(
        self,
        filter_str: str,
        max_results: int = 100,
        order_by: str = "timestamp desc"
    ) -> List[Dict[str, Any]]:
        """
        Query logs using Cloud Logging filter syntax.

        Args:
            filter_str: Cloud Logging filter string
            max_results: Maximum number of results to return
            order_by: Sort order (e.g., "timestamp desc")

        Returns:
            List of log entries as dictionaries
        """
        try:
            logger.info(f"Querying logs with filter: {filter_str}")

            entries = self.client.list_entries(
                filter_=filter_str,
                order_by=order_by,
                max_results=max_results
            )

            results = []
            for entry in entries:
                log_entry = {
                    'timestamp': entry.timestamp.isoformat() if entry.timestamp else None,
                    'severity': entry.severity,
                    'log_name': entry.log_name,
                    'resource': {
                        'type': entry.resource.type if entry.resource else None,
                        'labels': dict(entry.resource.labels) if entry.resource else {}
                    },
                    'labels': dict(entry.labels) if entry.labels else {},
                    'insert_id': entry.insert_id,
                    'trace': entry.trace,
                    'span_id': entry.span_id,
                }

                # Handle different payload types based on entry type
                if isinstance(entry, TextEntry):
                    log_entry['payload'] = entry.payload
                    log_entry['payload_type'] = 'text'
                elif isinstance(entry, StructEntry):
                    log_entry['payload'] = dict(entry.payload) if entry.payload else {}
                    log_entry['payload_type'] = 'json'
                elif isinstance(entry, ProtobufEntry):
                    log_entry['payload'] = str(entry.payload)
                    log_entry['payload_type'] = 'proto'
                else:
                    # Fallback for unknown entry types
                    if hasattr(entry, 'payload') and entry.payload:
                        log_entry['payload'] = str(entry.payload)
                        log_entry['payload_type'] = 'unknown'

                results.append(log_entry)

            logger.info(f"Retrieved {len(results)} log entries")
            return results

        except Exception as e:
            logger.error(f"Error querying logs: {e}")
            raise

    def query_logs_by_time_range(
        self,
        start_time: datetime,
        end_time: Optional[datetime] = None,
        log_name: Optional[str] = None,
        severity: Optional[str] = None,
        resource_type: Optional[str] = None,
        additional_filters: Optional[str] = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Query logs within a time range with optional filters.

        Args:
            start_time: Start of time range
            end_time: End of time range (default: now)
            log_name: Filter by log name
            severity: Filter by severity (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            resource_type: Filter by resource type
            additional_filters: Additional filter expressions
            max_results: Maximum number of results

        Returns:
            List of log entries
        """
        if end_time is None:
            end_time = datetime.now()

        # Build filter string
        filters = [
            f'timestamp >= "{start_time.isoformat()}Z"',
            f'timestamp <= "{end_time.isoformat()}Z"'
        ]

        if log_name:
            filters.append(f'logName="projects/{self.project_id}/logs/{log_name}"')

        if severity:
            filters.append(f'severity="{severity}"')

        if resource_type:
            filters.append(f'resource.type="{resource_type}"')

        if additional_filters:
            filters.append(additional_filters)

        filter_str = " AND ".join(filters)

        return self.query_logs(filter_str, max_results=max_results)

    def get_log_metrics(self) -> List[Dict[str, Any]]:
        """
        List log-based metrics.

        Returns:
            List of log metrics
        """
        try:
            parent = f"projects/{self.project_id}"
            metrics = self.logging_service.list_log_metrics(parent=parent)

            results = []
            for metric in metrics:
                results.append({
                    'name': metric.name,
                    'description': metric.description,
                    'filter': metric.filter,
                    'metric_descriptor': str(metric.metric_descriptor) if metric.metric_descriptor else None
                })

            logger.info(f"Retrieved {len(results)} log metrics")
            return results

        except Exception as e:
            logger.error(f"Error listing log metrics: {e}")
            raise

    def get_resource_types(self) -> List[str]:
        """
        Get unique resource types from recent logs.

        Returns:
            List of resource types
        """
        try:
            # Query recent logs to find resource types
            yesterday = datetime.now() - timedelta(days=1)
            filter_str = f'timestamp >= "{yesterday.isoformat()}Z"'

            entries = self.client.list_entries(
                filter_=filter_str,
                max_results=1000
            )

            resource_types = set()
            for entry in entries:
                if entry.resource and entry.resource.type:
                    resource_types.add(entry.resource.type)

            result = sorted(list(resource_types))
            logger.info(f"Found {len(result)} resource types")
            return result

        except Exception as e:
            logger.error(f"Error getting resource types: {e}")
            raise

    def get_log_severity_distribution(
        self,
        start_time: datetime,
        end_time: Optional[datetime] = None
    ) -> Dict[str, int]:
        """
        Get distribution of log severity levels in time range.

        Args:
            start_time: Start time
            end_time: End time (default: now)

        Returns:
            Dictionary mapping severity to count
        """
        try:
            logs = self.query_logs_by_time_range(
                start_time=start_time,
                end_time=end_time,
                max_results=1000
            )

            distribution = {}
            for log in logs:
                severity = log.get('severity', 'UNKNOWN')
                distribution[severity] = distribution.get(severity, 0) + 1

            return distribution

        except Exception as e:
            logger.error(f"Error getting severity distribution: {e}")
            raise

    def search_logs_by_text(
        self,
        search_text: str,
        start_time: Optional[datetime] = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Search logs by text content.

        Args:
            search_text: Text to search for
            start_time: Optional start time (default: last 24 hours)
            max_results: Maximum results

        Returns:
            List of matching log entries
        """
        if start_time is None:
            start_time = datetime.now() - timedelta(days=1)

        # Escape special characters
        search_text = search_text.replace('"', '\\"')

        # Note: We can only search textPayload directly. For jsonPayload, we'd need to specify
        # specific fields like jsonPayload.message, jsonPayload.error, etc.
        # We'll try common fields for structured logs
        filter_str = f'''timestamp >= "{start_time.isoformat()}Z" AND (
            textPayload=~"{search_text}" OR
            jsonPayload.message=~"{search_text}" OR
            jsonPayload.error=~"{search_text}" OR
            jsonPayload.executionId="{search_text}" OR
            jsonPayload.execution_id="{search_text}"
        )'''

        return self.query_logs(filter_str, max_results=max_results)

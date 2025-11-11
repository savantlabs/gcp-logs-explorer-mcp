"""
Service Account Manager for Google Cloud Authentication.
Handles service account authentication for accessing Google Cloud services.
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional

from google.oauth2 import service_account
from google.auth.credentials import Credentials

logger = logging.getLogger(__name__)


class ServiceAccountManager:
    """Manages service account authentication for Google Cloud services"""

    def __init__(self, project_id: str):
        """
        Initialize Service Account Manager.

        Args:
            project_id: Google Cloud project ID
        """
        self.project_id = project_id
        self.credentials: Optional[Credentials] = None

        # Default scopes for Cloud Logging
        self.scopes = [
            'https://www.googleapis.com/auth/cloud-platform',
            'https://www.googleapis.com/auth/logging.read',
            'https://www.googleapis.com/auth/logging.admin'
        ]

    def get_credentials(self) -> Credentials:
        """
        Get valid service account credentials.

        Tries multiple methods in order:
        1. GOOGLE_APPLICATION_CREDENTIALS environment variable (file path)
        2. GOOGLE_SERVICE_ACCOUNT_JSON environment variable (JSON string)
        3. Application Default Credentials (ADC)

        Returns:
            Valid Google service account credentials

        Raises:
            Exception: If authentication fails
        """
        if self.credentials:
            return self.credentials

        # Method 1: Try GOOGLE_APPLICATION_CREDENTIALS (file path)
        creds_file = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
        if creds_file:
            try:
                logger.info(f"Loading credentials from file: {creds_file}")
                self.credentials = service_account.Credentials.from_service_account_file(
                    creds_file,
                    scopes=self.scopes
                )
                logger.info("Successfully loaded credentials from file")
                return self.credentials
            except Exception as e:
                logger.warning(f"Failed to load credentials from file: {e}")

        # Method 2: Try GOOGLE_SERVICE_ACCOUNT_JSON (JSON string)
        creds_json = os.getenv('GOOGLE_SERVICE_ACCOUNT_JSON')
        if creds_json:
            try:
                logger.info("Loading credentials from environment variable JSON")
                service_account_info = json.loads(creds_json)
                self.credentials = service_account.Credentials.from_service_account_info(
                    service_account_info,
                    scopes=self.scopes
                )
                logger.info("Successfully loaded credentials from JSON string")
                return self.credentials
            except Exception as e:
                logger.warning(f"Failed to load credentials from JSON string: {e}")

        # Method 3: Try Application Default Credentials
        try:
            logger.info("Attempting to use Application Default Credentials")
            import google.auth

            credentials, project = google.auth.default(scopes=self.scopes)
            self.credentials = credentials

            if project:
                logger.info(f"Using Application Default Credentials for project: {project}")
            else:
                logger.info("Using Application Default Credentials")

            return self.credentials
        except Exception as e:
            logger.error(f"Failed to load Application Default Credentials: {e}")

        raise Exception(
            "Could not load credentials. Please set either:\n"
            "1. GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json\n"
            "2. GOOGLE_SERVICE_ACCOUNT_JSON='{...}' (JSON string)\n"
            "3. Or run 'gcloud auth application-default login'"
        )

    def is_authenticated(self) -> bool:
        """Check if valid credentials exist"""
        try:
            creds = self.get_credentials()
            return creds is not None
        except Exception:
            return False

    def get_service_account_email(self) -> Optional[str]:
        """
        Get the service account email if available.

        Returns:
            Service account email or None
        """
        if not self.credentials:
            try:
                self.get_credentials()
            except Exception:
                return None

        if isinstance(self.credentials, service_account.Credentials):
            return self.credentials.service_account_email

        return None

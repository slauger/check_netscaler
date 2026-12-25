"""
Base class for all check commands
"""

from abc import ABC, abstractmethod
from argparse import Namespace
from typing import Any, Dict, List, Optional

from check_netscaler.client import NITROClient


class CheckResult:
    """Result of a check command execution"""

    def __init__(
        self,
        status: int,
        message: str,
        perfdata: Optional[Dict[str, Any]] = None,
        long_output: Optional[List[str]] = None,
    ):
        """
        Initialize check result

        Args:
            status: Exit code (0=OK, 1=WARNING, 2=CRITICAL, 3=UNKNOWN)
            message: Main status message
            perfdata: Performance data dictionary
            long_output: Additional output lines
        """
        self.status = status
        self.message = message
        self.perfdata = perfdata or {}
        self.long_output = long_output or []


class BaseCommand(ABC):
    """Base class for all check commands"""

    def __init__(self, client: NITROClient, args: Namespace):
        """
        Initialize command

        Args:
            client: NITRO API client
            args: Parsed command-line arguments
        """
        self.client = client
        self.args = args

    @staticmethod
    def find_response_key(data: Dict[str, Any], objecttype: str) -> Optional[str]:
        """
        Find the key holding the objects of the given type in a NITRO response

        NITRO does not consistently use the lowercase object type as response
        key (e.g. "interface" is returned as "Interface"), so fall back to a
        case-insensitive lookup when there is no exact match.

        Args:
            data: Parsed NITRO API response
            objecttype: Requested object type (e.g. "lbvserver")

        Returns:
            The matching key of the response, or None if there is none
        """
        if objecttype in data:
            return objecttype

        wanted = objecttype.lower()
        for key in data:
            if isinstance(key, str) and key.lower() == wanted:
                return key

        return None

    @abstractmethod
    def execute(self) -> CheckResult:
        """
        Execute the check command

        Returns:
            CheckResult with status, message, and optional perfdata

        Raises:
            NITROException: On API errors
        """
        raise NotImplementedError("Subclasses must implement execute()")

"""
Network interfaces status check command
"""

import re
from typing import Any, Dict, List, Tuple

from check_netscaler.client.exceptions import NITROException
from check_netscaler.commands.base import BaseCommand, CheckResult
from check_netscaler.constants import (
    STATE_CRITICAL,
    STATE_OK,
    STATE_UNKNOWN,
)

# Performance data fields per endpoint
CONFIG_METRICS = ["rxbytes", "txbytes", "rxerrors", "txerrors"]
STAT_METRICS = [
    "totrxbytes",
    "tottxbytes",
    "totrxpkts",
    "tottxpkts",
    "errpktrx",
    "errpkttx",
    "rxbytesrate",
    "txbytesrate",
    "rxpktsrate",
    "txpktsrate",
    "errpktrxrate",
    "errpkttxrate",
]

# State fields of the stat endpoint (label in messages, field name)
STAT_STATE_FIELDS = [("intfstate", "curintfstate"), ("linkstate", "curlinkstate")]


class InterfacesCommand(BaseCommand):
    """Check network interfaces status"""

    @staticmethod
    def _check_config_interface(interface: Dict[str, Any]) -> Tuple[str, List[str], str]:
        """
        Evaluate an interface as returned by the config endpoint

        Returns:
            Tuple of device name, error messages and info message
        """
        devicename = interface.get("devicename", "Unknown")
        interface_errors = []

        # Check linkstate (1 = UP, 0 = DOWN)
        linkstate = interface.get("linkstate")
        if linkstate is not None:
            try:
                if int(linkstate) != 1:
                    interface_errors.append(f'interface {devicename} has linkstate "DOWN"')
            except (ValueError, TypeError):
                pass

        # Check intfstate (1 = UP, 0 = DOWN)
        intfstate = interface.get("intfstate")
        if intfstate is not None:
            try:
                if int(intfstate) != 1:
                    interface_errors.append(f'interface {devicename} has intfstate "DOWN"')
            except (ValueError, TypeError):
                pass

        # Check state (should be ENABLED)
        state = interface.get("state", "")
        if state != "ENABLED":
            interface_errors.append(f'interface {devicename} has state "{state}"')

        # Build interface info message
        actspeed = interface.get("actspeed", "N/A")
        actualmtu = interface.get("actualmtu", "N/A")
        vlan = interface.get("vlan", "N/A")
        intftype = interface.get("intftype", "N/A")

        info = (
            f"device: {devicename} "
            f"(speed: {actspeed}, MTU: {actualmtu}, VLAN: {vlan}, type: {intftype}) "
            f"{state}"
        )

        return devicename, interface_errors, info

    @staticmethod
    def _check_stat_interface(interface: Dict[str, Any]) -> Tuple[str, List[str], str]:
        """
        Evaluate an interface as returned by the stat endpoint

        The stat endpoint uses its own schema: the name is in "id", the state
        in "curintfstate" (UP/DOWN) and there is no speed, MTU, VLAN or type.

        Returns:
            Tuple of device name, error messages and info message
        """
        devicename = interface.get("id") or interface.get("devicename") or "Unknown"
        interface_errors = []

        # curintfstate is always expected, curlinkstate only if the appliance returns it
        intfstate = str(interface.get("curintfstate") or "UNKNOWN").upper()

        for label, field in STAT_STATE_FIELDS:
            if field != "curintfstate" and interface.get(field) is None:
                continue
            value = str(interface.get(field) or "UNKNOWN").upper()
            if value != "UP":
                interface_errors.append(f'interface {devicename} has {label} "{value}"')

        info = f"device: {devicename} {intfstate}"

        return devicename, interface_errors, info

    def execute(self) -> CheckResult:
        """
        Execute interfaces check

        Returns:
            CheckResult indicating interfaces status
        """
        try:
            # Get endpoint (default to config)
            endpoint = getattr(self.args, "endpoint", None) or "config"

            # Fetch data
            if endpoint == "config":
                data = self.client.get_config("interface")
            elif endpoint == "stat":
                data = self.client.get_stat("interface")
            else:
                return CheckResult(
                    status=STATE_UNKNOWN,
                    message=f"Invalid endpoint: {endpoint}",
                )

            response_key = self.find_response_key(data, "interface")
            if response_key is None:
                return CheckResult(
                    status=STATE_UNKNOWN,
                    message="interfaces: 'interface' not found in API response",
                )

            response = data[response_key]

            # Handle both single object and list
            if not isinstance(response, list):
                response = [response]

            if not response:
                return CheckResult(
                    status=STATE_UNKNOWN,
                    message="interfaces: no interfaces found",
                )

            # Compile filter and limit regex if provided
            filter_regex = None
            limit_regex = None

            if hasattr(self.args, "filter") and self.args.filter:
                try:
                    filter_regex = re.compile(self.args.filter)
                except re.error as e:
                    return CheckResult(
                        status=STATE_UNKNOWN,
                        message=f"Invalid filter regex: {e}",
                    )

            if hasattr(self.args, "limit") and self.args.limit:
                try:
                    limit_regex = re.compile(self.args.limit)
                except re.error as e:
                    return CheckResult(
                        status=STATE_UNKNOWN,
                        message=f"Invalid limit regex: {e}",
                    )

            # Check each interface
            messages: List[str] = []
            errors: List[str] = []
            worst_status = STATE_OK
            perfdata: Dict[str, float] = {}
            separator = getattr(self.args, "separator", ".")

            if endpoint == "stat":
                check_interface = self._check_stat_interface
                metrics = STAT_METRICS
            else:
                check_interface = self._check_config_interface
                metrics = CONFIG_METRICS

            for interface in response:
                devicename, interface_errors, info = check_interface(interface)

                # Apply filter (skip if matches)
                if filter_regex and filter_regex.search(devicename):
                    continue

                # Apply limit (skip if doesn't match)
                if limit_regex and not limit_regex.search(devicename):
                    continue

                if interface_errors:
                    worst_status = STATE_CRITICAL
                    errors.extend(interface_errors)

                messages.append(info)

                # Add performance data
                for metric in metrics:
                    if metric in interface:
                        try:
                            value = float(interface[metric])
                            label = f"{devicename}{separator}{metric}"
                            perfdata[label] = value
                        except (ValueError, TypeError):
                            pass

            # Build final message
            if errors:
                # Errors first, then status messages
                message = "interfaces: " + ", ".join(errors) + " - " + "; ".join(messages)
            else:
                message = "interfaces: " + "; ".join(messages)

            return CheckResult(
                status=worst_status,
                message=message,
                perfdata=perfdata,
            )

        except NITROException as e:
            return CheckResult(
                status=STATE_UNKNOWN,
                message=f"Error checking interfaces: {str(e)}",
            )
        except Exception as e:
            return CheckResult(
                status=STATE_UNKNOWN,
                message=f"Unexpected error: {str(e)}",
            )

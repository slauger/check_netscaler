"""Integration tests for commands reading the "Interface" response key"""

from argparse import Namespace

from check_netscaler.client import NITROClient
from check_netscaler.commands.interfaces import InterfacesCommand
from check_netscaler.commands.perfdata import PerfdataCommand
from check_netscaler.commands.state import StateCommand
from check_netscaler.constants import STATE_OK


def create_client(server):
    """Create a NITRO client for the mock server"""
    return NITROClient(
        hostname=server.host,
        port=server.port,
        username="nsroot",
        password="nsroot",
        ssl=False,
    )


class TestInterfaceResponseKeyIntegration:
    """Test commands against the capitalised "Interface" response key"""

    def test_interfaces_config(self, mock_nitro_server):
        """Test interfaces command on the config endpoint"""
        with create_client(mock_nitro_server) as client:
            args = Namespace(
                command="interfaces",
                endpoint=None,
                separator=".",
                filter=None,
                limit=None,
            )

            result = InterfacesCommand(client, args).execute()

            assert result.status == STATE_OK
            assert "device: 0/1" in result.message
            assert "device: 1/1" in result.message

    def test_interfaces_stat(self, mock_nitro_server):
        """Test interfaces command on the stat endpoint"""
        with create_client(mock_nitro_server) as client:
            args = Namespace(
                command="interfaces",
                endpoint="stat",
                separator=".",
                filter=None,
                limit=None,
            )

            result = InterfacesCommand(client, args).execute()

            assert result.status == STATE_OK
            assert result.message == "interfaces: device: 0/1 UP; device: 1/1 UP"
            assert result.perfdata["0/1.totrxbytes"] == 500000000.0
            assert result.perfdata["1/1.rxbytesrate"] == 1200.0

    def test_perfdata_interface(self, mock_nitro_server):
        """Test perfdata command with objecttype interface"""
        with create_client(mock_nitro_server) as client:
            args = Namespace(
                command="perfdata",
                objecttype="interface",
                objectname="totrxbytes,tottxbytes",
                endpoint="stat",
                label="id",
                separator=".",
            )

            result = PerfdataCommand(client, args).execute()

            assert result.status == STATE_OK
            assert "0/1.totrxbytes" in result.perfdata

    def test_state_interface(self, mock_nitro_server):
        """Test state command with objecttype interface"""
        with create_client(mock_nitro_server) as client:
            args = Namespace(
                command="state",
                objecttype="interface",
                objectname=None,
                filter=None,
                limit=None,
            )

            result = StateCommand(client, args).execute()

            assert "not found" not in result.message.lower()
            assert "no interface" not in result.message.lower()

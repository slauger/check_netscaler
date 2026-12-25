"""
Tests for the command base class
"""

from check_netscaler.commands.base import BaseCommand


class TestFindResponseKey:
    """Test lookup of the object key in NITRO responses"""

    def test_exact_match(self):
        """Test that the lowercase object type is found"""
        data = {"errorcode": 0, "lbvserver": []}

        assert BaseCommand.find_response_key(data, "lbvserver") == "lbvserver"

    def test_capitalised_key(self):
        """Test that a differently cased response key is found"""
        data = {"errorcode": 0, "Interface": []}

        assert BaseCommand.find_response_key(data, "interface") == "Interface"

    def test_capitalised_objecttype(self):
        """Test that a differently cased object type is found"""
        data = {"errorcode": 0, "lbvserver": []}

        assert BaseCommand.find_response_key(data, "LBVserver") == "lbvserver"

    def test_exact_match_preferred(self):
        """Test that an exact match wins over a case-insensitive one"""
        data = {"Interface": ["a"], "interface": ["b"]}

        assert BaseCommand.find_response_key(data, "interface") == "interface"

    def test_missing_key(self):
        """Test that a missing object type returns None"""
        data = {"errorcode": 0, "message": "Done"}

        assert BaseCommand.find_response_key(data, "interface") is None

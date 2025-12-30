"""Tests for command handlers."""

import pytest
from argparse import Namespace
from unittest.mock import patch, MagicMock

from xterm.commands import (
    dispatch,
    handle_timeline,
    handle_tweet,
    handle_like,
    handle_search,
    handle_logout,
)
from xterm.client import MockXClient, Tweet, User
from datetime import datetime


@pytest.fixture
def mock_browser_client():
    """Fixture that mocks get_browser_client to return a MockXClient."""
    with patch("xterm.commands.get_browser_client") as mock_get_client:
        mock_get_client.return_value = MockXClient()
        yield mock_get_client


class TestDispatch:
    """Tests for command dispatch."""

    def test_dispatch_unknown_command(self, capsys):
        """Unknown command returns error."""
        args = Namespace(command="unknown")
        result = dispatch(args)
        assert result == 1

        captured = capsys.readouterr()
        assert "Unknown command" in captured.err

    def test_dispatch_auth_command(self, mock_browser_client):
        """Auth command is dispatched correctly."""
        args = Namespace(command="auth", auth_command="test", debug=False)
        result = dispatch(args)
        assert result == 0

    def test_dispatch_timeline_home(self, mock_browser_client):
        """Timeline home command is dispatched correctly."""
        args = Namespace(
            command="timeline",
            timeline_type="home",
            limit=5,
            debug=False,
        )
        result = dispatch(args)
        assert result == 0

    def test_dispatch_timeline_user(self, mock_browser_client):
        """Timeline user command is dispatched correctly."""
        args = Namespace(
            command="timeline",
            timeline_type="user",
            handle="elonmusk",
            limit=5,
            debug=False,
        )
        result = dispatch(args)
        assert result == 0


class TestHandleLogout:
    """Tests for logout command handler."""

    def test_logout_no_session(self, capsys, tmp_path):
        """Logout with no session shows info message."""
        args = Namespace(command="logout")

        # Mock Path.home() to return tmp_path so we don't touch real dirs
        with patch("xterm.commands.Path.home", return_value=tmp_path):
            result = handle_logout(args)
            assert result == 0

            captured = capsys.readouterr()
            assert "No active session" in captured.out

    def test_logout_with_session(self, capsys, tmp_path):
        """Logout with existing session clears it."""
        args = Namespace(command="logout")

        # Create fake browser data directory
        browser_data = tmp_path / ".xterm" / "browser_data"
        browser_data.mkdir(parents=True)
        (browser_data / "test_file").touch()

        with patch("xterm.commands.Path.home", return_value=tmp_path):
            result = handle_logout(args)
            assert result == 0
            assert not browser_data.exists()

            captured = capsys.readouterr()
            assert "session cleared" in captured.out


class TestHandleTimeline:
    """Tests for timeline command handler."""

    def test_timeline_home(self, capsys, mock_browser_client):
        """Home timeline displays tweets."""
        args = Namespace(
            command="timeline",
            timeline_type="home",
            limit=3,
            debug=False,
        )
        result = handle_timeline(args)
        assert result == 0

        captured = capsys.readouterr()
        assert "Home Timeline" in captured.out

    def test_timeline_user(self, capsys, mock_browser_client):
        """User timeline displays tweets."""
        args = Namespace(
            command="timeline",
            timeline_type="user",
            handle="elonmusk",
            limit=3,
            debug=False,
        )
        result = handle_timeline(args)
        assert result == 0

        captured = capsys.readouterr()
        assert "@elonmusk" in captured.out

    def test_timeline_invalid_type(self, capsys, mock_browser_client):
        """Invalid timeline type returns error."""
        args = Namespace(
            command="timeline",
            timeline_type=None,
            debug=False,
        )
        result = handle_timeline(args)
        assert result == 1


class TestHandleTweet:
    """Tests for tweet command handler."""

    def test_tweet_with_text(self, capsys, mock_browser_client):
        """Posting a tweet with text succeeds."""
        args = Namespace(
            command="tweet",
            text="Hello from tests!",
            editor=False,
            debug=False,
        )
        result = handle_tweet(args)
        assert result == 0

        captured = capsys.readouterr()
        assert "Tweet posted" in captured.out
        assert "Hello from tests!" in captured.out

    def test_tweet_without_text_and_no_editor(self, capsys, mock_browser_client):
        """Posting without text and not using editor fails."""
        args = Namespace(
            command="tweet",
            text=None,
            editor=False,
            debug=False,
        )

        # Mock open_editor to return None
        with patch("xterm.commands.open_editor", return_value=None):
            result = handle_tweet(args)
            assert result == 1


class TestHandleLike:
    """Tests for like command handler."""

    def test_like_tweet(self, capsys, mock_browser_client):
        """Liking a tweet succeeds."""
        args = Namespace(
            command="like",
            tweet_id="123456",
            debug=False,
        )
        result = handle_like(args)
        assert result == 0

        captured = capsys.readouterr()
        assert "Liked" in captured.out


class TestHandleSearch:
    """Tests for search command handler."""

    def test_search_tweets(self, capsys, mock_browser_client):
        """Searching tweets succeeds."""
        args = Namespace(
            command="search",
            query="python",
            from_user=None,
            limit=5,
            debug=False,
        )
        result = handle_search(args)
        assert result == 0

        captured = capsys.readouterr()
        assert "Search: python" in captured.out

    def test_search_with_from_user(self, capsys, mock_browser_client):
        """Searching with from_user filter succeeds."""
        args = Namespace(
            command="search",
            query="ai",
            from_user="elonmusk",
            limit=3,
            debug=False,
        )
        result = handle_search(args)
        assert result == 0

"""Tests for the CLI module."""

import pytest
from xterm.cli import create_parser, main


class TestParser:
    """Tests for the argument parser."""

    def test_parser_exists(self):
        """Parser can be created."""
        parser = create_parser()
        assert parser is not None

    def test_version_flag(self):
        """Version flag works."""
        parser = create_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--version"])
        assert exc_info.value.code == 0

    def test_help_flag(self, capsys):
        """Help flag prints help."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0

    def test_debug_flag(self):
        """Debug flag is parsed."""
        parser = create_parser()
        args = parser.parse_args(["--debug", "auth", "test"])
        assert args.debug is True



class TestLoginCommand:
    """Tests for login subcommand."""

    def test_login_parsing(self):
        """Login command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["login"])
        assert args.command == "login"

    def test_login_manual_flag(self):
        """Login --manual flag is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["login", "--manual"])
        assert args.command == "login"
        assert args.manual is True

    def test_login_with_credentials(self):
        """Login with username/password is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["login", "-u", "testuser", "-p", "testpass"])
        assert args.username == "testuser"
        assert args.password == "testpass"


class TestLogoutCommand:
    """Tests for logout command."""

    def test_logout_parsing(self):
        """Logout command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["logout"])
        assert args.command == "logout"


class TestAuthCommand:
    """Tests for auth subcommands."""

    def test_auth_test_parsing(self):
        """Auth test command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["auth", "test"])
        assert args.command == "auth"
        assert args.auth_command == "test"

    def test_auth_status_parsing(self):
        """Auth status command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["auth", "status"])
        assert args.command == "auth"
        assert args.auth_command == "status"


class TestTimelineCommand:
    """Tests for timeline subcommands."""

    def test_home_timeline_parsing(self):
        """Home timeline command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["timeline", "home"])
        assert args.command == "timeline"
        assert args.timeline_type == "home"
        assert args.limit == 20  # default

    def test_home_timeline_with_limit(self):
        """Home timeline with limit is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["timeline", "home", "--limit", "10"])
        assert args.limit == 10

    def test_user_timeline_parsing(self):
        """User timeline command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["timeline", "user", "elonmusk"])
        assert args.command == "timeline"
        assert args.timeline_type == "user"
        assert args.handle == "elonmusk"


class TestTweetCommand:
    """Tests for tweet command."""

    def test_tweet_with_text(self):
        """Tweet with text is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["tweet", "Hello world!"])
        assert args.command == "tweet"
        assert args.text == "Hello world!"

    def test_tweet_with_editor_flag(self):
        """Tweet with editor flag is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["tweet", "--editor"])
        assert args.command == "tweet"
        assert args.editor is True


class TestReplyCommand:
    """Tests for reply command."""

    def test_reply_parsing(self):
        """Reply command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["reply", "123456", "Nice tweet!"])
        assert args.command == "reply"
        assert args.tweet_id == "123456"
        assert args.text == "Nice tweet!"


class TestLikeCommands:
    """Tests for like/unlike commands."""

    def test_like_parsing(self):
        """Like command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["like", "123456"])
        assert args.command == "like"
        assert args.tweet_id == "123456"

    def test_unlike_parsing(self):
        """Unlike command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["unlike", "123456"])
        assert args.command == "unlike"
        assert args.tweet_id == "123456"


class TestRepostCommand:
    """Tests for repost command."""

    def test_repost_parsing(self):
        """Repost command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["repost", "123456"])
        assert args.command == "repost"
        assert args.tweet_id == "123456"


class TestQuoteCommand:
    """Tests for quote command."""

    def test_quote_parsing(self):
        """Quote command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["quote", "123456", "Interesting!"])
        assert args.command == "quote"
        assert args.tweet_id == "123456"
        assert args.text == "Interesting!"


class TestDeleteCommand:
    """Tests for delete command."""

    def test_delete_parsing(self):
        """Delete command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["delete", "123456"])
        assert args.command == "delete"
        assert args.tweet_id == "123456"
        assert args.yes is False

    def test_delete_with_yes_flag(self):
        """Delete with --yes flag is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["delete", "123456", "--yes"])
        assert args.yes is True


class TestSearchCommand:
    """Tests for search command."""

    def test_search_parsing(self):
        """Search command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["search", "python"])
        assert args.command == "search"
        assert args.query == "python"
        assert args.limit == 20  # default

    def test_search_with_from_user(self):
        """Search with --from flag is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["search", "python", "--from", "elonmusk"])
        assert args.from_user == "elonmusk"

    def test_search_with_limit(self):
        """Search with --limit flag is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["search", "python", "--limit", "50"])
        assert args.limit == 50


class TestMentionsCommand:
    """Tests for mentions command."""

    def test_mentions_parsing(self):
        """Mentions command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["mentions"])
        assert args.command == "mentions"
        assert args.limit == 20  # default


class TestThreadCommand:
    """Tests for thread command."""

    def test_thread_parsing(self):
        """Thread command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["thread", "123456"])
        assert args.command == "thread"
        assert args.tweet_id == "123456"


class TestTuiCommand:
    """Tests for TUI command."""

    def test_tui_parsing(self):
        """TUI command is parsed correctly."""
        parser = create_parser()
        args = parser.parse_args(["tui"])
        assert args.command == "tui"

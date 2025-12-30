"""
Command-line interface for xterm.

This module defines the main CLI entry point and argument parsing for xterm.
It handles command-line arguments and dispatches to the appropriate command
handlers in the commands module.
"""

import argparse
import sys
from typing import Optional, List

from xterm import __version__


# ASCII art banner
BANNER = r"""
██╗  ██╗    ████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ █████╗ ██╗
╚██╗██╔╝    ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗██║
 ╚███╔╝        ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║███████║██║
 ██╔██╗        ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██╔══██║██║
██╔╝ ██╗       ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██║  ██║███████╗
╚═╝  ╚═╝       ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝
"""


def show_banner():
    """Display the ASCII art banner."""
    print(BANNER)


def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure the argument parser.

    Returns:
        Configured ArgumentParser with all subcommands and options.
    """
    parser = argparse.ArgumentParser(
        prog="xterm",
        description="A terminal-based X.com (Twitter) client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  xterm                        Launch interactive mode
  xterm login --manual         Log in via browser
  xterm timeline home          View your home timeline
  xterm timeline user elonmusk View a user's timeline
  xterm tweet "Hello world!"   Post a new tweet
  xterm like 1234567890        Like a tweet by ID
  xterm search "python"        Search for tweets

For more information, visit: https://github.com/example/xterm
        """,
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug output",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Login command
    login_parser = subparsers.add_parser("login", help="Log in to X.com")
    login_parser.add_argument("--manual", action="store_true", help="Open browser for manual login")
    login_parser.add_argument("--username", "-u", help="Your X.com username or email")
    login_parser.add_argument("--password", "-p", help="Your X.com password")

    # Logout command
    subparsers.add_parser("logout", help="Log out and clear saved session")

    # Auth command (kept for compatibility)
    auth_parser = subparsers.add_parser("auth", help="Authentication commands")
    auth_subparsers = auth_parser.add_subparsers(dest="auth_command")
    auth_subparsers.add_parser("test", help="Test connectivity and show authenticated user")
    auth_subparsers.add_parser("status", help="Show current login status")

    # Timeline command
    timeline_parser = subparsers.add_parser("timeline", help="View timelines")
    timeline_subparsers = timeline_parser.add_subparsers(dest="timeline_type")

    home_parser = timeline_subparsers.add_parser("home", help="View your home timeline")
    home_parser.add_argument("--limit", type=int, default=20, help="Number of tweets to show")
    home_parser.add_argument("--page", type=int, default=1, help="Page number")

    user_parser = timeline_subparsers.add_parser("user", help="View a user's timeline")
    user_parser.add_argument("handle", help="User handle (without @)")
    user_parser.add_argument("--limit", type=int, default=20, help="Number of tweets to show")
    user_parser.add_argument("--page", type=int, default=1, help="Page number")

    # Mentions command
    mentions_parser = subparsers.add_parser("mentions", help="View your mentions/notifications")
    mentions_parser.add_argument("--limit", type=int, default=20, help="Number of mentions to show")

    # Thread command
    thread_parser = subparsers.add_parser("thread", help="View a tweet thread")
    thread_parser.add_argument("tweet_id", help="Tweet URL or ID")

    # Tweet command
    tweet_parser = subparsers.add_parser("tweet", help="Post a new tweet")
    tweet_parser.add_argument("text", nargs="?", help="Tweet text (opens editor if not provided)")
    tweet_parser.add_argument("--editor", "-e", action="store_true", help="Open editor for composing")

    # Reply command
    reply_parser = subparsers.add_parser("reply", help="Reply to a tweet")
    reply_parser.add_argument("tweet_id", help="Tweet URL or ID to reply to")
    reply_parser.add_argument("text", nargs="?", help="Reply text (opens editor if not provided)")

    # Like command
    like_parser = subparsers.add_parser("like", help="Like a tweet")
    like_parser.add_argument("tweet_id", help="Tweet URL or ID to like")

    # Unlike command
    unlike_parser = subparsers.add_parser("unlike", help="Unlike a tweet")
    unlike_parser.add_argument("tweet_id", help="Tweet URL or ID to unlike")

    # Repost command
    repost_parser = subparsers.add_parser("repost", help="Repost (retweet) a tweet")
    repost_parser.add_argument("tweet_id", help="Tweet URL or ID to repost")

    # Quote command
    quote_parser = subparsers.add_parser("quote", help="Quote a tweet")
    quote_parser.add_argument("tweet_id", help="Tweet URL or ID to quote")
    quote_parser.add_argument("text", nargs="?", help="Quote text (opens editor if not provided)")

    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete a tweet")
    delete_parser.add_argument("tweet_id", help="Tweet ID to delete")
    delete_parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search for tweets")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--from", dest="from_user", help="Filter by user")
    search_parser.add_argument("--limit", type=int, default=20, help="Number of results")

    # TUI command
    tui_parser = subparsers.add_parser("tui", help="Launch interactive TUI mode")

    return parser


def main(args: Optional[List[str]] = None) -> int:
    """
    Main entry point for the CLI.

    Args:
        args: Command-line arguments. If None, uses sys.argv.

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    # Show banner on startup
    show_banner()

    parser = create_parser()
    parsed_args = parser.parse_args(args)

    # If no command, launch interactive mode
    if parsed_args.command is None:
        from xterm.interactive import run_interactive
        try:
            return run_interactive()
        except KeyboardInterrupt:
            print("\nInterrupted.")
            return 130
        except Exception as e:
            if getattr(parsed_args, 'debug', False):
                raise
            print(f"Error: {e}", file=sys.stderr)
            return 1

    # Import commands module here to avoid circular imports
    from xterm import commands

    try:
        return commands.dispatch(parsed_args)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except Exception as e:
        if parsed_args.debug:
            raise
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

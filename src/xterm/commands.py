"""
Command implementations for xterm CLI.

This module contains the handler functions for all CLI commands (login, logout,
timeline, tweet, like, search, etc.). Each handler takes parsed arguments and
returns an exit code.
"""

import getpass
import os
import sys
from argparse import Namespace
from pathlib import Path
from typing import Optional

from xterm.client import XClient
from xterm.display import Display


# Global client instance (to persist browser session across commands)
_browser_client = None


def get_browser_client() -> XClient:
    """
    Get or create a browser-based X.com client.

    The client is cached globally to reuse the browser session across commands.

    Returns:
        A BrowserXClient instance.
    """
    global _browser_client

    if _browser_client is None:
        from xterm.browser_client import BrowserXClient
        _browser_client = BrowserXClient(headless=True)

    return _browser_client


def close_browser_client():
    """Close the browser client."""
    global _browser_client
    if _browser_client is not None:
        _browser_client.close()
        _browser_client = None


def dispatch(args: Namespace) -> int:
    """Dispatch to the appropriate command handler."""
    command = args.command

    handlers = {
        "login": handle_login,
        "logout": handle_logout,
        "auth": handle_auth,
        "timeline": handle_timeline,
        "mentions": handle_mentions,
        "thread": handle_thread,
        "tweet": handle_tweet,
        "reply": handle_reply,
        "like": handle_like,
        "unlike": handle_unlike,
        "repost": handle_repost,
        "quote": handle_quote,
        "delete": handle_delete,
        "search": handle_search,
        "tui": handle_tui,
    }

    handler = handlers.get(command)
    if handler is None:
        print(f"Unknown command: {command}", file=sys.stderr)
        return 1

    try:
        result = handler(args)
        return result
    finally:
        # Close browser after command completes
        if command not in ('login', 'logout', 'tui'):
            close_browser_client()


def handle_login(args: Namespace) -> int:
    """Handle login command."""
    display = Display()

    from xterm.browser_client import BrowserXClient

    client = BrowserXClient(headless=False)

    try:
        if args.manual:
            # Manual login - open browser and let user log in
            display.show_info("Opening browser for manual login...")
            if client.login_manual():
                display.show_success("Login successful! Session saved.")
                return 0
            else:
                display.show_error("Login failed")
                return 1
        else:
            # Automatic login with credentials
            username = args.username
            password = args.password

            if not username:
                username = input("Username or email: ")
            if not password:
                password = getpass.getpass("Password: ")

            display.show_info("Logging in...")
            if client.login(username, password):
                display.show_success("Login successful! Session saved.")
                return 0
            else:
                display.show_error("Login failed")
                return 1

    except Exception as e:
        display.show_error(str(e))
        if "verification" in str(e).lower() or "unusual" in str(e).lower():
            display.show_info("Try: xterm login --manual")
        return 1
    finally:
        client.close()


def handle_logout(args: Namespace) -> int:
    """Handle logout command."""
    import shutil
    display = Display()

    browser_data_dir = Path.home() / ".xterm" / "browser_data"
    session_dir = Path.home() / ".xterm" / "session"

    cleared = False

    if browser_data_dir.exists():
        shutil.rmtree(browser_data_dir)
        cleared = True

    if session_dir.exists():
        shutil.rmtree(session_dir)
        cleared = True

    if cleared:
        display.show_success("Logged out - session cleared")
    else:
        display.show_info("No active session found")

    return 0


def handle_auth(args: Namespace) -> int:
    """Handle auth commands."""
    display = Display()

    if args.auth_command == "test":
        try:
            client = get_browser_client()
            user = client.verify_credentials()
            display.show_auth_success(user)
            return 0
        except Exception as e:
            display.show_error(f"Not logged in: {e}")
            display.show_login_help()
            return 1

    elif args.auth_command == "status":
        browser_data_dir = Path.home() / ".xterm" / "browser_data"
        if browser_data_dir.exists():
            display.show_info("Browser session exists, checking validity...")
            try:
                client = get_browser_client()
                if client.is_logged_in():
                    display.show_success("Logged in and session is valid")
                    return 0
                else:
                    display.show_error("Session expired - please login again")
                    return 1
            except Exception as e:
                display.show_error(f"Could not verify session: {e}")
                return 1
        else:
            display.show_info("Not logged in")
            display.show_login_help()
            return 1
    else:
        print("Usage: xterm auth [test|status]", file=sys.stderr)
        return 1


def handle_timeline(args: Namespace) -> int:
    """Handle timeline commands."""
    display = Display()

    try:
        client = get_browser_client()
    except Exception as e:
        display.show_error(str(e))
        return 1

    timeline_type = args.timeline_type

    try:
        if timeline_type == "home":
            display.show_info("Loading home timeline...")
            tweets = client.get_home_timeline(limit=args.limit)
            display.show_timeline(tweets, title="Home Timeline")
            return 0
        elif timeline_type == "user":
            display.show_info(f"Loading @{args.handle}'s timeline...")
            tweets = client.get_user_timeline(args.handle, limit=args.limit)
            display.show_timeline(tweets, title=f"@{args.handle}'s Timeline")
            return 0
        else:
            print("Usage: xterm timeline [home|user <handle>]", file=sys.stderr)
            return 1
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_mentions(args: Namespace) -> int:
    """Handle mentions command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info("Loading mentions...")
        mentions = client.get_mentions(limit=args.limit)
        display.show_timeline(mentions, title="Mentions")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_thread(args: Namespace) -> int:
    """Handle thread command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info("Loading thread...")
        thread = client.get_thread(args.tweet_id)
        display.show_thread(thread)
        return 0
    except Exception as e:
        display.show_error(str(e))
        return 1


def handle_tweet(args: Namespace) -> int:
    """Handle tweet command."""
    display = Display()

    text = args.text
    if not text or args.editor:
        text = open_editor()
        if not text:
            display.show_error("Tweet text is required")
            return 1

    try:
        client = get_browser_client()
        display.show_info("Posting tweet...")
        tweet = client.post_tweet(text)
        display.show_tweet_posted(tweet)
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_reply(args: Namespace) -> int:
    """Handle reply command."""
    display = Display()

    text = args.text
    if not text:
        text = open_editor()
        if not text:
            display.show_error("Reply text is required")
            return 1

    try:
        client = get_browser_client()
        display.show_info("Posting reply...")
        reply = client.reply_to_tweet(args.tweet_id, text)
        display.show_tweet_posted(reply, action="Reply posted")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_like(args: Namespace) -> int:
    """Handle like command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info("Liking tweet...")
        client.like_tweet(args.tweet_id)
        display.show_success(f"Liked tweet")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_unlike(args: Namespace) -> int:
    """Handle unlike command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info("Unliking tweet...")
        client.unlike_tweet(args.tweet_id)
        display.show_success(f"Unliked tweet")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_repost(args: Namespace) -> int:
    """Handle repost command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info("Reposting...")
        client.repost_tweet(args.tweet_id)
        display.show_success(f"Reposted tweet")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_quote(args: Namespace) -> int:
    """Handle quote command."""
    display = Display()

    text = args.text
    if not text:
        text = open_editor()
        if not text:
            display.show_error("Quote text is required")
            return 1

    try:
        client = get_browser_client()
        display.show_info("Posting quote...")
        quote = client.quote_tweet(args.tweet_id, text)
        display.show_tweet_posted(quote, action="Quote posted")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_delete(args: Namespace) -> int:
    """Handle delete command."""
    display = Display()

    if not args.yes:
        confirm = input(f"Are you sure you want to delete this tweet? [y/N] ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return 0

    try:
        client = get_browser_client()
        display.show_info("Deleting tweet...")
        client.delete_tweet(args.tweet_id)
        display.show_success(f"Deleted tweet")
        return 0
    except Exception as e:
        display.show_error(str(e))
        if "not logged in" in str(e).lower():
            display.show_login_help()
        return 1


def handle_search(args: Namespace) -> int:
    """Handle search command."""
    display = Display()

    try:
        client = get_browser_client()
        display.show_info(f"Searching for '{args.query}'...")
        tweets = client.search_tweets(
            args.query,
            from_user=args.from_user,
            limit=args.limit
        )
        display.show_timeline(tweets, title=f"Search: {args.query}")
        return 0
    except Exception as e:
        display.show_error(str(e))
        return 1


def handle_tui(args: Namespace) -> int:
    """Handle TUI command."""
    try:
        from xterm.tui import run_tui
        return run_tui()
    except ImportError:
        print("TUI mode requires the 'textual' library.", file=sys.stderr)
        print("Install it with: pip install xterm-cli[tui]", file=sys.stderr)
        return 1


def open_editor() -> Optional[str]:
    """Open the default editor for composing text."""
    import subprocess
    import tempfile

    editor = os.environ.get("EDITOR", os.environ.get("VISUAL", "nano"))

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        temp_path = f.name

    try:
        subprocess.run([editor, temp_path], check=True)
        with open(temp_path, "r") as f:
            content = f.read().strip()
        return content if content else None
    except subprocess.CalledProcessError:
        return None
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)

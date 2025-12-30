"""
Interactive terminal mode for xterm.

This module provides a keyboard-driven interactive interface for browsing
X.com in the terminal. Use arrow keys to navigate between tweets and
access quick actions like liking, reposting, and replying.

Launch with: xterm (no arguments) or xterm --mock for demo mode.
"""

import sys
import webbrowser
from typing import List, Optional

from xterm.client import XClient, Tweet
from xterm.display import Display
from xterm.images import display_image, display_image_placeholder


class InteractiveMode:
    """
    Interactive terminal interface for browsing X.com.

    Provides a vim-like navigation experience with keyboard shortcuts
    for viewing timelines, taking actions, and composing tweets.

    Controls:
        Arrow keys / j,k: Navigate between tweets
        Enter: Show actions menu
        h: Home timeline
        m: Mentions
        s: Search
        u: View user
        n: New tweet
        r: Refresh
        q: Quit
    """

    def __init__(self, client: XClient):
        """
        Initialize interactive mode.

        Args:
            client: X.com API client to use for operations.
        """
        self.client = client
        self.display = Display()
        self.tweets: List[Tweet] = []
        self.selected_index = 0
        self.current_view = "home"
        self.running = True

    def run(self):
        """Run the interactive mode."""
        self._clear_screen()
        self._load_timeline()
        self._main_loop()

    def _clear_screen(self):
        """Clear the terminal screen."""
        print("\033[2J\033[H", end="")

    def _load_timeline(self):
        """Load the home timeline."""
        self.current_view = "home"
        self._clear_screen()
        print("Loading home timeline...\n")
        try:
            self.tweets = self.client.get_home_timeline(limit=20)
            self.selected_index = 0
            self._render_current()
        except Exception as e:
            print(f"Error: {e}")
            input("Press Enter to continue...")

    def _load_mentions(self):
        """Load mentions."""
        self.current_view = "mentions"
        self._clear_screen()
        print("Loading mentions...\n")
        try:
            self.tweets = self.client.get_mentions(limit=20)
            self.selected_index = 0
            self._render_current()
        except Exception as e:
            print(f"Error: {e}")
            input("Press Enter to continue...")

    def _load_user(self, username: str):
        """Load a user's timeline."""
        self.current_view = f"user:{username}"
        self._clear_screen()
        print(f"Loading @{username}...\n")
        try:
            self.tweets = self.client.get_user_timeline(username, limit=20)
            self.selected_index = 0
            self._render_current()
        except Exception as e:
            print(f"Error: {e}")
            input("Press Enter to continue...")

    def _search(self, query: str):
        """Search for tweets."""
        self.current_view = f"search:{query}"
        self._clear_screen()
        print(f"Searching for '{query}'...\n")
        try:
            self.tweets = self.client.search_tweets(query, limit=20)
            self.selected_index = 0
            self._render_current()
        except Exception as e:
            print(f"Error: {e}")
            input("Press Enter to continue...")

    def _render_current(self):
        """Render the current tweet."""
        self._clear_screen()

        if not self.tweets:
            print("No tweets to display.\n")
            print("[h] Home  [m] Mentions  [s] Search  [u] User  [q] Quit")
            return

        tweet = self.tweets[self.selected_index]

        # Header with navigation info
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"  Tweet {self.selected_index + 1} of {len(self.tweets)}  │  ", end="")

        # Show current view
        if self.current_view == "home":
            print("Home Timeline")
        elif self.current_view == "mentions":
            print("Mentions")
        elif self.current_view.startswith("user:"):
            print(f"@{self.current_view.split(':')[1]}")
        elif self.current_view.startswith("search:"):
            print(f"Search: {self.current_view.split(':')[1]}")

        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        # Author
        verified = " ✓" if tweet.author.verified else ""
        print(f"  \033[1m{tweet.author.name}\033[0m{verified}")
        print(f"  \033[2m@{tweet.author.username}\033[0m\n")

        # Full tweet text
        print(f"  {tweet.text}\n")

        # Display images if present
        if tweet.media_urls:
            for url in tweet.media_urls:
                if not display_image(url, width=50):
                    display_image_placeholder(len(tweet.media_urls))
                    break
            print()

        # Engagement stats
        print(f"  \033[2m♡ {self._format_count(tweet.like_count)}  "
              f"⟲ {self._format_count(tweet.repost_count)}  "
              f"↩ {self._format_count(tweet.reply_count)}\033[0m\n")

        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        # Navigation help
        print("  \033[7m ← \033[0m Prev   \033[7m → \033[0m Next   \033[7m Enter \033[0m Actions   \033[7m q \033[0m Quit\n")

    def _format_count(self, n: int) -> str:
        """Format a number with K/M suffix."""
        if n >= 1000000:
            return f"{n/1000000:.1f}M"
        elif n >= 1000:
            return f"{n/1000:.1f}K"
        return str(n)

    def _get_key(self) -> str:
        """Get a single keypress."""
        import tty
        import termios

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)

            # Handle special keys
            if ch == '\x1b':  # Escape sequence
                ch2 = sys.stdin.read(1)
                if ch2 == '[':
                    ch3 = sys.stdin.read(1)
                    if ch3 == 'A':
                        return 'up'
                    elif ch3 == 'B':
                        return 'down'
                    elif ch3 == 'C':
                        return 'right'
                    elif ch3 == 'D':
                        return 'left'
                return 'esc'
            elif ch == '\r' or ch == '\n':
                return 'enter'
            elif ch == '\x03':  # Ctrl+C
                return 'quit'
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    def _main_loop(self):
        """Main interaction loop."""
        while self.running:
            try:
                key = self._get_key()
            except Exception:
                continue

            if key in ('q', 'quit'):
                self.running = False
                self._clear_screen()
                print("Goodbye!\n")

            elif key in ('right', 'down', 'j'):
                if self.selected_index < len(self.tweets) - 1:
                    self.selected_index += 1
                    self._render_current()

            elif key in ('left', 'up', 'k'):
                if self.selected_index > 0:
                    self.selected_index -= 1
                    self._render_current()

            elif key == 'enter':
                self._show_actions_menu()

            elif key == 'h':
                self._load_timeline()

            elif key == 'm':
                self._load_mentions()

            elif key == 's':
                self._prompt_search()

            elif key == 'u':
                self._prompt_user()

            elif key == 'n':
                self._compose_tweet()

            elif key == 'r':
                self._refresh()

    def _show_actions_menu(self):
        """Show actions menu for the current tweet."""
        if not self.tweets:
            return

        tweet = self.tweets[self.selected_index]

        self._clear_screen()

        # Show tweet preview
        verified = " ✓" if tweet.author.verified else ""
        print(f"  \033[1m{tweet.author.name}\033[0m{verified} @{tweet.author.username}\n")

        # Truncate for menu view
        text = tweet.text
        if len(text) > 100:
            text = text[:97] + "..."
        print(f"  {text}\n")

        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
        print("  What would you like to do?\n")
        print("    \033[7m 1 \033[0m  ♡  Like")
        print("    \033[7m 2 \033[0m  ⟲  Repost")
        print("    \033[7m 3 \033[0m  ↩  Reply")
        print("    \033[7m 4 \033[0m  🔗  Open in browser")
        print("    \033[7m 5 \033[0m  👤  View author's profile")
        print()
        print("    \033[7m Esc \033[0m  Back")
        print()

        while True:
            key = self._get_key()

            if key in ('esc', 'q', 'left'):
                self._render_current()
                return

            elif key == '1':
                self._do_like(tweet)
                return

            elif key == '2':
                self._do_repost(tweet)
                return

            elif key == '3':
                self._do_reply(tweet)
                return

            elif key == '4':
                self._do_open_browser(tweet)
                return

            elif key == '5':
                self._load_user(tweet.author.username)
                return

    def _do_like(self, tweet: Tweet):
        """Like a tweet."""
        print(f"\n  Liking tweet...", end="")
        sys.stdout.flush()
        try:
            self.client.like_tweet(tweet.id)
            print(f"\r  \033[32m✓ Liked!\033[0m                    ")
        except Exception as e:
            print(f"\r  \033[31m✗ Error: {e}\033[0m")

        input("\n  Press Enter to continue...")
        self._render_current()

    def _do_repost(self, tweet: Tweet):
        """Repost a tweet."""
        print(f"\n  Reposting...", end="")
        sys.stdout.flush()
        try:
            self.client.repost_tweet(tweet.id)
            print(f"\r  \033[32m✓ Reposted!\033[0m                    ")
        except Exception as e:
            print(f"\r  \033[31m✗ Error: {e}\033[0m")

        input("\n  Press Enter to continue...")
        self._render_current()

    def _do_reply(self, tweet: Tweet):
        """Reply to a tweet."""
        # Need to exit raw mode for input
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        print(f"\n  Reply to @{tweet.author.username}:")
        print("  (Press Enter to send, Ctrl+C to cancel)\n")

        try:
            reply_text = input("  > ")
            if reply_text.strip():
                print(f"\n  Sending reply...", end="")
                sys.stdout.flush()
                self.client.reply_to_tweet(tweet.id, reply_text)
                print(f"\r  \033[32m✓ Reply sent!\033[0m                    ")
            else:
                print("  Cancelled (empty reply)")
        except KeyboardInterrupt:
            print("\n  Cancelled")
        except Exception as e:
            print(f"\n  \033[31m✗ Error: {e}\033[0m")

        input("\n  Press Enter to continue...")
        self._render_current()

    def _do_open_browser(self, tweet: Tweet):
        """Open tweet in browser."""
        url = f"https://x.com/{tweet.author.username}/status/{tweet.id}"
        webbrowser.open(url)
        print(f"\n  \033[32m✓ Opened in browser\033[0m")
        input("\n  Press Enter to continue...")
        self._render_current()

    def _compose_tweet(self):
        """Compose a new tweet."""
        self._clear_screen()
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("  Compose New Tweet")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
        print("  (Press Enter to send, Ctrl+C to cancel)\n")

        # Exit raw mode for input
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        try:
            tweet_text = input("  > ")
            if tweet_text.strip():
                print(f"\n  Posting...", end="")
                sys.stdout.flush()
                self.client.post_tweet(tweet_text)
                print(f"\r  \033[32m✓ Tweet posted!\033[0m                    ")
            else:
                print("  Cancelled (empty tweet)")
        except KeyboardInterrupt:
            print("\n  Cancelled")
        except Exception as e:
            print(f"\n  \033[31m✗ Error: {e}\033[0m")

        input("\n  Press Enter to continue...")
        self._render_current()

    def _prompt_search(self):
        """Prompt for search query."""
        self._clear_screen()
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("  Search")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        try:
            query = input("  Search for: ")
            if query.strip():
                self._search(query.strip())
            else:
                self._render_current()
        except KeyboardInterrupt:
            self._render_current()

    def _prompt_user(self):
        """Prompt for username."""
        self._clear_screen()
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("  View User Profile")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        try:
            username = input("  Username: @")
            if username.strip():
                self._load_user(username.strip().lstrip('@'))
            else:
                self._render_current()
        except KeyboardInterrupt:
            self._render_current()

    def _refresh(self):
        """Refresh current view."""
        if self.current_view == "home":
            self._load_timeline()
        elif self.current_view == "mentions":
            self._load_mentions()
        elif self.current_view.startswith("user:"):
            self._load_user(self.current_view.split(":")[1])
        elif self.current_view.startswith("search:"):
            self._search(self.current_view.split(":")[1])


def run_interactive() -> int:
    """Run interactive mode."""
    from xterm.browser_client import BrowserXClient
    client = BrowserXClient(headless=True)

    # Check if logged in
    try:
        if not client.is_logged_in():
            print("Not logged in. Please run: xterm login --manual")
            client.close()
            return 1
    except Exception as e:
        print(f"Error checking login: {e}")
        print("Please run: xterm login --manual")
        client.close()
        return 1

    try:
        app = InteractiveMode(client)
        app.run()
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1
    finally:
        client.close()

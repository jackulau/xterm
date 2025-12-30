"""
Display utilities for xterm terminal output.

This module provides the Display class for rendering tweets, timelines,
and other output to the terminal. It uses the rich library for enhanced
formatting when available, with a plain-text fallback.
"""

import sys
from datetime import datetime
from typing import List, Optional

from xterm.client import Tweet, User
from xterm.config import Config

# Use rich for pretty output when available, otherwise fall back to plain text
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class Display:
    """
    Handles terminal display output with rich formatting.

    Uses the rich library for styled output (boxes, colors, tables) when
    available, with automatic fallback to plain text rendering.
    """

    def __init__(self, use_rich: bool = True):
        """
        Initialize the display handler.

        Args:
            use_rich: Whether to use rich formatting (if available).
        """
        self.use_rich = use_rich and RICH_AVAILABLE
        if self.use_rich:
            self.console = Console()

    def _format_time_ago(self, dt: datetime) -> str:
        """Format a datetime as a human-readable time ago string."""
        now = datetime.now()
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)

        diff = now - dt
        seconds = diff.total_seconds()

        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes}m ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours}h ago"
        elif seconds < 604800:
            days = int(seconds / 86400)
            return f"{days}d ago"
        else:
            return dt.strftime("%b %d, %Y")

    def _format_number(self, n: int) -> str:
        """Format a number with K/M suffix for large values."""
        if n >= 1000000:
            return f"{n/1000000:.1f}M"
        elif n >= 1000:
            return f"{n/1000:.1f}K"
        return str(n)

    def show_tweet(self, tweet: Tweet, show_border: bool = True) -> None:
        """Display a single tweet."""
        if self.use_rich:
            self._show_tweet_rich(tweet, show_border)
        else:
            self._show_tweet_plain(tweet)

    def _show_tweet_rich(self, tweet: Tweet, show_border: bool = True) -> None:
        """Display a tweet using rich formatting."""
        # Build the header
        verified = " ✓" if tweet.author.verified else ""
        header = Text()
        header.append(tweet.author.name, style="bold")
        header.append(verified, style="cyan")
        header.append(f" @{tweet.author.username}", style="dim")
        header.append(f" · {self._format_time_ago(tweet.created_at)}", style="dim")

        # Build the content
        content = Text()
        content.append(str(header))
        content.append("\n\n")
        content.append(tweet.text)
        content.append("\n\n")

        # Engagement stats
        stats = Text()
        stats.append(f"♡ {self._format_number(tweet.like_count)}", style="dim")
        stats.append("  ", style="dim")
        stats.append(f"⟲ {self._format_number(tweet.repost_count)}", style="dim")
        stats.append("  ", style="dim")
        stats.append(f"↩ {self._format_number(tweet.reply_count)}", style="dim")
        stats.append(f"  ID: {tweet.id}", style="dim")
        content.append(stats)

        if show_border:
            panel = Panel(content, box=box.ROUNDED, padding=(0, 1))
            self.console.print(panel)
        else:
            self.console.print(content)
            self.console.print()

    def _show_tweet_plain(self, tweet: Tweet) -> None:
        """Display a tweet using plain text."""
        verified = " [✓]" if tweet.author.verified else ""
        print(f"{tweet.author.name}{verified} @{tweet.author.username} · {self._format_time_ago(tweet.created_at)}")
        print()
        print(tweet.text)
        print()
        print(f"♡ {self._format_number(tweet.like_count)}  ⟲ {self._format_number(tweet.repost_count)}  ↩ {self._format_number(tweet.reply_count)}  ID: {tweet.id}")
        print("-" * 60)

    def show_timeline(self, tweets: List[Tweet], title: Optional[str] = None) -> None:
        """Display a list of tweets as a timeline."""
        if not tweets:
            self.show_info("No tweets to display.")
            return

        if title:
            if self.use_rich:
                self.console.print(f"\n[bold]{title}[/bold]\n")
            else:
                print(f"\n{title}\n{'=' * len(title)}\n")

        for tweet in tweets:
            self.show_tweet(tweet)

    def show_thread(self, tweets: List[Tweet]) -> None:
        """Display a tweet thread."""
        if not tweets:
            self.show_info("No tweets in thread.")
            return

        if self.use_rich:
            self.console.print("\n[bold]Thread[/bold]\n")
        else:
            print("\nThread\n======\n")

        for i, tweet in enumerate(tweets):
            if i > 0:
                if self.use_rich:
                    self.console.print("  │", style="dim")
                else:
                    print("  |")
            self.show_tweet(tweet)

    def show_tweet_posted(self, tweet: Tweet, action: str = "Tweet posted") -> None:
        """Display confirmation that a tweet was posted."""
        if self.use_rich:
            self.console.print(f"\n[green]✓ {action}![/green]\n")
        else:
            print(f"\n✓ {action}!\n")

        self.show_tweet(tweet)

        url = f"https://x.com/{tweet.author.username}/status/{tweet.id}"
        if self.use_rich:
            self.console.print(f"[dim]View at: {url}[/dim]\n")
        else:
            print(f"View at: {url}\n")

    def show_auth_success(self, user: User) -> None:
        """Display successful authentication."""
        if self.use_rich:
            self.console.print("\n[green]✓ Authentication successful![/green]\n")
            table = Table(show_header=False, box=box.SIMPLE)
            table.add_column("Field", style="dim")
            table.add_column("Value")

            verified = "Yes" if user.verified else "No"
            table.add_row("Name", user.name)
            table.add_row("Username", f"@{user.username}")
            table.add_row("User ID", user.id)
            table.add_row("Verified", verified)
            table.add_row("Followers", self._format_number(user.followers_count))
            table.add_row("Following", self._format_number(user.following_count))
            table.add_row("Tweets", self._format_number(user.tweet_count))

            self.console.print(table)
        else:
            print("\n✓ Authentication successful!\n")
            verified = "Yes" if user.verified else "No"
            print(f"Name:      {user.name}")
            print(f"Username:  @{user.username}")
            print(f"User ID:   {user.id}")
            print(f"Verified:  {verified}")
            print(f"Followers: {self._format_number(user.followers_count)}")
            print(f"Following: {self._format_number(user.following_count)}")
            print(f"Tweets:    {self._format_number(user.tweet_count)}")

    def show_config_status(self, config: Config) -> None:
        """Display current configuration status."""
        if self.use_rich:
            self.console.print("\n[bold]Configuration Status[/bold]\n")
            table = Table(show_header=False, box=box.SIMPLE)
            table.add_column("Field", style="dim")
            table.add_column("Status")

            # Show masked values
            def mask(value: str) -> str:
                if not value:
                    return "[red]Not set[/red]"
                return f"[green]{value[:4]}...{value[-4:]}[/green]"

            table.add_row("API Key", mask(config.api_key))
            table.add_row("API Secret", mask(config.api_secret))
            table.add_row("Access Token", mask(config.access_token))
            table.add_row("Access Token Secret", mask(config.access_token_secret))
            table.add_row("Bearer Token", mask(config.bearer_token) if config.bearer_token else "[dim]Not set (optional)[/dim]")

            self.console.print(table)
        else:
            print("\nConfiguration Status\n")

            def mask(value: Optional[str]) -> str:
                if not value:
                    return "Not set"
                return f"{value[:4]}...{value[-4:]}"

            print(f"API Key:             {mask(config.api_key)}")
            print(f"API Secret:          {mask(config.api_secret)}")
            print(f"Access Token:        {mask(config.access_token)}")
            print(f"Access Token Secret: {mask(config.access_token_secret)}")
            print(f"Bearer Token:        {mask(config.bearer_token) if config.bearer_token else 'Not set (optional)'}")

    def show_auth_help(self) -> None:
        """Display help for setting up authentication."""
        help_text = """
To authenticate with X.com, you need API credentials from the X Developer Portal.

Option 1: Environment Variables
  export X_API_KEY="your_api_key"
  export X_API_SECRET="your_api_secret"
  export X_ACCESS_TOKEN="your_access_token"
  export X_ACCESS_TOKEN_SECRET="your_access_token_secret"

Option 2: Config File (~/.xterm/config.json)
  {
    "api_key": "your_api_key",
    "api_secret": "your_api_secret",
    "access_token": "your_access_token",
    "access_token_secret": "your_access_token_secret"
  }

Get your credentials at: https://developer.twitter.com/en/portal/dashboard
"""
        if self.use_rich:
            self.console.print(Panel(help_text.strip(), title="Authentication Setup", box=box.ROUNDED))
        else:
            print(help_text)

    def show_login_help(self) -> None:
        """Display help for logging in."""
        help_text = """
To use xterm, you need to log in to your X.com account.

Option 1: Manual login (recommended for first time)
  xterm login --manual

  This opens a browser window where you can log in normally,
  including handling 2FA if you have it enabled.

Option 2: Direct login
  xterm login

  You'll be prompted for your username and password.
  Note: This may not work if X.com requires additional verification.

After logging in, your session is saved and you won't need to
log in again until your session expires.
"""
        if self.use_rich:
            self.console.print(Panel(help_text.strip(), title="Login Help", box=box.ROUNDED))
        else:
            print(help_text)

    def show_error(self, message: str) -> None:
        """Display an error message."""
        if self.use_rich:
            from rich.console import Console
            err_console = Console(stderr=True)
            err_console.print(f"[red]Error:[/red] {message}")
        else:
            print(f"Error: {message}", file=sys.stderr)

    def show_success(self, message: str) -> None:
        """Display a success message."""
        if self.use_rich:
            self.console.print(f"[green]✓[/green] {message}")
        else:
            print(f"✓ {message}")

    def show_info(self, message: str) -> None:
        """Display an informational message."""
        if self.use_rich:
            self.console.print(f"[blue]ℹ[/blue] {message}")
        else:
            print(f"ℹ {message}")

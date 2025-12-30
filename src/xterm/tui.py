"""
TUI (Terminal User Interface) mode for xterm.

This module provides a rich text-based user interface using the Textual
framework. It offers a more visual experience compared to the basic
interactive mode.

Requirements:
    pip install xterm-cli[tui]

Launch with: xterm tui or xterm --mock tui
"""

import webbrowser
from typing import Optional

try:
    from textual.app import App, ComposeResult
    from textual.binding import Binding
    from textual.containers import Container, Vertical, VerticalScroll
    from textual.widgets import Header, Footer, Static, Input, Button, Label
    from textual.screen import ModalScreen
    from textual import on
    TEXTUAL_AVAILABLE = True
except ImportError:
    TEXTUAL_AVAILABLE = False

from xterm.client import XClient, Tweet


if TEXTUAL_AVAILABLE:

    class TweetWidget(Static):
        """Widget for displaying a single tweet."""

        def __init__(self, tweet: Tweet, **kwargs):
            super().__init__(**kwargs)
            self.tweet = tweet

        def compose(self) -> ComposeResult:
            verified = " ✓" if self.tweet.author.verified else ""
            header = f"[bold]{self.tweet.author.name}[/bold]{verified} @{self.tweet.author.username}"

            content = f"""{header}
{self.tweet.text}

♡ {self.tweet.like_count}  ⟲ {self.tweet.repost_count}  ↩ {self.tweet.reply_count}  ID: {self.tweet.id}"""

            yield Label(content)

    class ComposeScreen(ModalScreen[str]):
        """Modal screen for composing a tweet."""

        BINDINGS = [
            Binding("escape", "cancel", "Cancel"),
            Binding("ctrl+enter", "submit", "Post"),
        ]

        def __init__(self, title: str = "Compose Tweet", reply_to: Optional[str] = None):
            super().__init__()
            self.title_text = title
            self.reply_to = reply_to

        def compose(self) -> ComposeResult:
            yield Container(
                Static(f"[bold]{self.title_text}[/bold]"),
                Input(placeholder="What's happening?", id="tweet-input"),
                Container(
                    Button("Post", variant="primary", id="post-btn"),
                    Button("Cancel", id="cancel-btn"),
                    id="button-row",
                ),
                id="compose-dialog",
            )

        @on(Button.Pressed, "#post-btn")
        def on_post(self) -> None:
            input_widget = self.query_one("#tweet-input", Input)
            self.dismiss(input_widget.value)

        @on(Button.Pressed, "#cancel-btn")
        def action_cancel(self) -> None:
            self.dismiss("")

        def action_submit(self) -> None:
            input_widget = self.query_one("#tweet-input", Input)
            self.dismiss(input_widget.value)

    class XTermTUI(App):
        """TUI application for xterm."""

        CSS = """
        #compose-dialog {
            width: 60;
            height: 12;
            border: solid green;
            background: $surface;
            padding: 1;
        }

        #button-row {
            height: 3;
            align: center middle;
        }

        #tweet-input {
            margin: 1 0;
        }

        TweetWidget {
            border: solid $primary;
            margin: 1;
            padding: 1;
        }

        .selected {
            border: double $accent;
        }
        """

        BINDINGS = [
            Binding("q", "quit", "Quit"),
            Binding("r", "refresh", "Refresh"),
            Binding("n", "new_tweet", "New Tweet"),
            Binding("l", "like", "Like"),
            Binding("t", "repost", "Repost"),
            Binding("o", "open_browser", "Open in Browser"),
            Binding("j", "next", "Next"),
            Binding("k", "prev", "Previous"),
            Binding("h", "home_timeline", "Home"),
            Binding("m", "mentions", "Mentions"),
            Binding("s", "search", "Search"),
            Binding("?", "show_help", "Help"),
        ]

        def __init__(self, client: XClient):
            super().__init__()
            self.client = client
            self.tweets: list[Tweet] = []
            self.selected_index = 0
            self.current_view = "home"

        def compose(self) -> ComposeResult:
            yield Header()
            yield VerticalScroll(id="timeline")
            yield Footer()

        def on_mount(self) -> None:
            self.load_home_timeline()

        def load_home_timeline(self) -> None:
            self.current_view = "home"
            self.title = "xterm - Home Timeline"
            try:
                self.tweets = self.client.get_home_timeline(limit=20)
                self.selected_index = 0
                self.refresh_timeline()
            except Exception as e:
                self.notify(f"Error loading timeline: {e}", severity="error")

        def load_mentions(self) -> None:
            self.current_view = "mentions"
            self.title = "xterm - Mentions"
            try:
                self.tweets = self.client.get_mentions(limit=20)
                self.selected_index = 0
                self.refresh_timeline()
            except Exception as e:
                self.notify(f"Error loading mentions: {e}", severity="error")

        def refresh_timeline(self) -> None:
            timeline = self.query_one("#timeline", VerticalScroll)
            timeline.remove_children()

            for i, tweet in enumerate(self.tweets):
                widget = TweetWidget(tweet)
                if i == self.selected_index:
                    widget.add_class("selected")
                timeline.mount(widget)

        def action_refresh(self) -> None:
            if self.current_view == "home":
                self.load_home_timeline()
            elif self.current_view == "mentions":
                self.load_mentions()
            self.notify("Refreshed!")

        def action_next(self) -> None:
            if self.selected_index < len(self.tweets) - 1:
                self.selected_index += 1
                self.refresh_timeline()

        def action_prev(self) -> None:
            if self.selected_index > 0:
                self.selected_index -= 1
                self.refresh_timeline()

        def action_home_timeline(self) -> None:
            self.load_home_timeline()

        def action_mentions(self) -> None:
            self.load_mentions()

        def action_new_tweet(self) -> None:
            def handle_result(text: str) -> None:
                if text:
                    try:
                        self.client.post_tweet(text)
                        self.notify("Tweet posted!")
                        self.action_refresh()
                    except Exception as e:
                        self.notify(f"Error: {e}", severity="error")

            self.push_screen(ComposeScreen(), handle_result)

        def action_like(self) -> None:
            if not self.tweets:
                return
            tweet = self.tweets[self.selected_index]
            try:
                self.client.like_tweet(tweet.id)
                self.notify(f"Liked tweet by @{tweet.author.username}")
            except Exception as e:
                self.notify(f"Error: {e}", severity="error")

        def action_repost(self) -> None:
            if not self.tweets:
                return
            tweet = self.tweets[self.selected_index]
            try:
                self.client.repost_tweet(tweet.id)
                self.notify(f"Reposted tweet by @{tweet.author.username}")
            except Exception as e:
                self.notify(f"Error: {e}", severity="error")

        def action_open_browser(self) -> None:
            if not self.tweets:
                return
            tweet = self.tweets[self.selected_index]
            url = f"https://x.com/{tweet.author.username}/status/{tweet.id}"
            webbrowser.open(url)
            self.notify(f"Opened in browser")

        def action_search(self) -> None:
            def handle_query(query: str) -> None:
                if query:
                    self.current_view = "search"
                    self.title = f"xterm - Search: {query}"
                    try:
                        self.tweets = self.client.search_tweets(query, limit=20)
                        self.selected_index = 0
                        self.refresh_timeline()
                    except Exception as e:
                        self.notify(f"Error: {e}", severity="error")

            self.push_screen(ComposeScreen(title="Search"), handle_query)

        def action_show_help(self) -> None:
            help_text = """
Keyboard Shortcuts:
  j/k     - Navigate down/up
  h       - Home timeline
  m       - Mentions
  s       - Search
  n       - New tweet
  l       - Like selected tweet
  t       - Repost selected tweet
  o       - Open in browser
  r       - Refresh
  q       - Quit
  ?       - Show this help
"""
            self.notify(help_text, timeout=10)


def run_tui() -> int:
    """Run the TUI application."""
    if not TEXTUAL_AVAILABLE:
        print("TUI mode requires the 'textual' library.")
        print("Install it with: pip install xterm-cli[tui]")
        return 1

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
        app = XTermTUI(client)
        app.run()
        return 0
    finally:
        client.close()

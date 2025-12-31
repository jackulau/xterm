"""
TUI (Terminal User Interface) mode for xterm.

This module provides a rich text-based user interface using the Textual
framework. It offers a more visual experience compared to the basic
interactive mode.

Requirements:
    pip install xterm-cli[tui]

Launch with: xterm tui or xterm --mock tui
"""

import os
import subprocess
import tempfile
import webbrowser
from pathlib import Path
from typing import Optional, List

try:
    from textual.app import App, ComposeResult
    from textual.binding import Binding
    from textual.containers import Container, Horizontal, Vertical, VerticalScroll
    from textual.widgets import Header, Footer, Static, Input, Button, Label
    from textual.screen import ModalScreen
    from textual import on
    from textual.message import Message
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

    # Result type for compose screen - includes text and images
    class ComposeResult:
        """Result from compose screen with text and optional images."""
        def __init__(self, text: str, images: List[str] = None):
            self.text = text
            self.images = images or []

    class ImagePreview(Static, can_focus=True):
        """Widget showing an attached image preview."""

        BINDINGS = [
            Binding("enter", "remove", "Remove"),
            Binding("backspace", "remove", "Remove"),
            Binding("delete", "remove", "Remove"),
        ]

        class Removed(Message):
            """Message sent when image is removed."""
            def __init__(self, index: int):
                self.index = index
                super().__init__()

        def __init__(self, path: str, index: int, **kwargs):
            super().__init__(**kwargs)
            self.path = path
            self.index = index

        def compose(self):
            filename = Path(self.path).name
            # Truncate long filenames
            if len(filename) > 20:
                filename = filename[:17] + "..."
            yield Label(f"📷 {filename} [dim](Enter to remove)[/dim]")

        def action_remove(self) -> None:
            """Remove this image."""
            self.post_message(self.Removed(self.index))

    class ComposeScreen(ModalScreen):
        """Modal screen for composing a tweet with image support."""

        BINDINGS = [
            Binding("escape", "cancel", "Cancel"),
            Binding("ctrl+enter", "submit", "Post"),
            Binding("ctrl+v", "paste_image", "Paste Image", show=False),
        ]

        # Allowed image extensions
        ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}

        def __init__(self, title: str = "Compose Tweet", reply_to: Optional[str] = None, show_images: bool = True):
            super().__init__()
            self.title_text = title
            self.reply_to = reply_to
            self.show_images = show_images
            self.attached_images: List[str] = []

        def compose(self):
            from textual.app import ComposeResult as TextualComposeResult
            widgets = [
                Static(f"[bold]{self.title_text}[/bold]"),
                Input(placeholder="What's happening?" if self.show_images else "Search...", id="tweet-input"),
            ]

            if self.show_images:
                widgets.extend([
                    Container(id="image-previews"),
                    Static("[dim]Ctrl+V to paste image • Drag & drop supported[/dim]", id="image-hint"),
                ])

            widgets.append(
                Horizontal(
                    Button("Post" if self.show_images else "Search", variant="primary", id="post-btn"),
                    Button("Cancel", id="cancel-btn"),
                    id="button-row",
                )
            )

            yield Container(*widgets, id="compose-dialog")

        def _validate_image(self, path: str) -> Optional[str]:
            """Validate image path and return resolved path or None."""
            # Clean up the path (handle drag-drop escaping and quotes)
            path = path.strip().strip("'\"")

            # Handle file:// URLs from drag-drop
            if path.startswith("file://"):
                path = path[7:]

            # Expand user and resolve
            img_path = Path(path).expanduser().resolve()

            # Check exists
            if not img_path.exists():
                return None

            # Check is file
            if not img_path.is_file():
                return None

            # Check extension
            if img_path.suffix.lower() not in self.ALLOWED_EXTENSIONS:
                return None

            # Check readable
            if not os.access(img_path, os.R_OK):
                return None

            # Check size (5MB for images, 15MB for GIFs)
            max_size = 15 * 1024 * 1024 if img_path.suffix.lower() == '.gif' else 5 * 1024 * 1024
            if img_path.stat().st_size > max_size:
                return None

            return str(img_path)

        def _refresh_previews(self) -> None:
            """Refresh the image preview display."""
            preview_container = self.query_one("#image-previews", Container)
            preview_container.remove_children()

            for i, path in enumerate(self.attached_images):
                preview_container.mount(ImagePreview(path, i))

        def on_paste(self, event) -> None:
            """Handle paste events - detect if it's a file path."""
            text = event.text
            if not text or not self.show_images:
                return

            # Check if the pasted text looks like a file path to an image
            validated = self._validate_image(text)
            if validated:
                if len(self.attached_images) >= 4:
                    self.notify("Maximum 4 images allowed", severity="warning")
                    event.prevent_default()
                    return

                if validated not in self.attached_images:
                    self.attached_images.append(validated)
                    self._refresh_previews()
                    self.notify(f"Image attached: {Path(validated).name}")
                    event.prevent_default()  # Don't paste the path as text
                else:
                    self.notify("Image already attached", severity="warning")
                    event.prevent_default()

        @on(Button.Pressed, "#post-btn")
        def on_post(self) -> None:
            input_widget = self.query_one("#tweet-input", Input)
            # Return both text and images
            result = ComposeResult(input_widget.value, self.attached_images.copy())
            self.dismiss(result)

        @on(Button.Pressed, "#cancel-btn")
        def action_cancel(self) -> None:
            self.dismiss(ComposeResult("", []))

        def action_submit(self) -> None:
            input_widget = self.query_one("#tweet-input", Input)
            result = ComposeResult(input_widget.value, self.attached_images.copy())
            self.dismiss(result)

        @on(ImagePreview.Removed)
        def on_image_removed(self, event: ImagePreview.Removed) -> None:
            """Handle image removal via keyboard or click."""
            if 0 <= event.index < len(self.attached_images):
                removed = self.attached_images.pop(event.index)
                self._refresh_previews()
                self.notify(f"Removed: {Path(removed).name}")
                # Return focus to tweet input
                self.query_one("#tweet-input", Input).focus()

        def _get_clipboard_text(self) -> Optional[str]:
            """Get text content from clipboard."""
            try:
                # macOS
                result = subprocess.run(
                    ["pbpaste"],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0:
                    return result.stdout.strip()
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            try:
                # Linux with xclip
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard", "-o"],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0:
                    return result.stdout.strip()
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            return None

        def _get_clipboard_image(self) -> Optional[str]:
            """Get image from clipboard and save to temp file. Returns path or None."""
            # Try pngpaste (macOS - install via: brew install pngpaste)
            try:
                temp_path = tempfile.mktemp(suffix=".png")
                result = subprocess.run(
                    ["pngpaste", temp_path],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0 and os.path.exists(temp_path):
                    # Verify it's a valid image file with content
                    if os.path.getsize(temp_path) > 0:
                        return temp_path
                    os.unlink(temp_path)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            # Try osascript for macOS (works without extra tools)
            try:
                temp_path = tempfile.mktemp(suffix=".png")
                # AppleScript to save clipboard image
                script = f'''
                    set theFile to POSIX file "{temp_path}"
                    try
                        set imgData to the clipboard as «class PNGf»
                        set fileRef to open for access theFile with write permission
                        write imgData to fileRef
                        close access fileRef
                        return "ok"
                    on error
                        return "no image"
                    end try
                '''
                result = subprocess.run(
                    ["osascript", "-e", script],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0 and "ok" in result.stdout:
                    if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                        return temp_path
                # Clean up if failed
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            # Try xclip for Linux
            try:
                temp_path = tempfile.mktemp(suffix=".png")
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard", "-t", "image/png", "-o"],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0 and result.stdout:
                    with open(temp_path, "wb") as f:
                        f.write(result.stdout)
                    if os.path.getsize(temp_path) > 0:
                        return temp_path
                    os.unlink(temp_path)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            return None

        def action_paste_image(self) -> None:
            """Handle Ctrl+V to paste image from clipboard."""
            if not self.show_images:
                return

            if len(self.attached_images) >= 4:
                self.notify("Maximum 4 images allowed", severity="warning")
                return

            # First try to get clipboard as text (might be a file path)
            clipboard_text = self._get_clipboard_text()
            if clipboard_text:
                # Check if it looks like a file path
                validated = self._validate_image(clipboard_text)
                if validated:
                    if validated not in self.attached_images:
                        self.attached_images.append(validated)
                        self._refresh_previews()
                        self.notify(f"Pasted: {Path(validated).name}")
                        return
                    else:
                        self.notify("Image already attached", severity="warning")
                        return

            # Try to get actual image data from clipboard
            image_path = self._get_clipboard_image()
            if image_path:
                self.attached_images.append(image_path)
                self._refresh_previews()
                self.notify("Pasted image from clipboard")
                return

            self.notify("No image in clipboard", severity="warning")

    class XTermTUI(App):
        """TUI application for xterm."""

        CSS = """
        #compose-dialog {
            width: 70;
            height: auto;
            max-height: 20;
            border: solid green;
            background: $surface;
            padding: 1;
        }

        #button-row {
            height: 3;
            align: center middle;
            margin-top: 1;
        }

        #tweet-input {
            margin: 1 0;
        }

        #image-previews {
            height: auto;
            max-height: 4;
        }

        #image-hint {
            color: $text-muted;
        }

        ImagePreview {
            height: 1;
            background: $primary-darken-2;
            padding: 0 1;
        }

        ImagePreview:focus {
            background: $error;
        }

        ImagePreview:hover {
            background: $error-darken-1;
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
            def handle_result(result: ComposeResult) -> None:
                if result.text:
                    try:
                        images = result.images if result.images else None
                        self.client.post_tweet(result.text, image_paths=images)
                        if images:
                            self.notify(f"Tweet posted with {len(images)} image(s)!")
                        else:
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
            def handle_query(result: ComposeResult) -> None:
                query = result.text
                if query:
                    self.current_view = "search"
                    self.title = f"xterm - Search: {query}"
                    try:
                        self.tweets = self.client.search_tweets(query, limit=20)
                        self.selected_index = 0
                        self.refresh_timeline()
                    except Exception as e:
                        self.notify(f"Error: {e}", severity="error")

            self.push_screen(ComposeScreen(title="Search", show_images=False), handle_query)

        def action_show_help(self) -> None:
            help_text = """
Keyboard Shortcuts:
  j/k     - Navigate down/up
  h       - Home timeline
  m       - Mentions
  s       - Search
  n       - New tweet (supports images!)
  l       - Like selected tweet
  t       - Repost selected tweet
  o       - Open in browser
  r       - Refresh
  q       - Quit
  ?       - Show this help

In compose dialog:
  Ctrl+V  - Paste image from clipboard
  Ctrl+Enter - Post tweet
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
            print("Not logged in. Please run: xterm login")
            client.close()
            return 1
    except Exception as e:
        print(f"Error checking login: {e}")
        print("Please run: xterm login")
        client.close()
        return 1

    try:
        app = XTermTUI(client)
        app.run()
        return 0
    finally:
        client.close()

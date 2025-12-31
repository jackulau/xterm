"""
Browser-based X.com client using Playwright.

This module provides a browser automation client for X.com that works without
requiring API credentials. It uses Playwright to control a real Chrome browser,
allowing authentication via the normal X.com login flow.

Session data is persisted in ~/.xterm/browser_data/ so you only need to log
in once. The browser runs in headless mode by default for normal operations.

Usage:
    client = BrowserXClient(headless=True)
    client.login_manual()  # Opens browser for login
    tweets = client.get_home_timeline()
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from xterm.client import XClient, Tweet, User


class BrowserXClient(XClient):
    """
    X.com client using browser automation with Playwright.

    Uses a real Chrome browser to interact with X.com, avoiding API limitations.
    Session is persisted in ~/.xterm/browser_data/ for reuse across sessions.

    Args:
        headless: Run browser without visible window (default True).
    """

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._browser = None
        self._context = None
        self._page = None
        self._user: Optional[User] = None
        self._session_dir = Path.home() / ".xterm" / "session"
        self._user_data_dir = Path.home() / ".xterm" / "browser_data"

    def _get_session_path(self) -> Path:
        """Get path to session storage file."""
        self._session_dir.mkdir(parents=True, exist_ok=True)
        return self._session_dir / "browser_state.json"

    def _ensure_browser(self):
        """Ensure browser is launched."""
        if self._page is not None:
            return

        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()

        # Use persistent context with user data directory for more realistic browser
        self._user_data_dir.mkdir(parents=True, exist_ok=True)

        # Use the system's real Chrome browser instead of Playwright's Chromium
        # This avoids detection since it's an actual Chrome installation
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(self._user_data_dir),
            headless=self.headless,
            channel="chrome",  # Use real Chrome, not Playwright Chromium
            viewport={"width": 1440, "height": 900},
            locale="en-US",
            timezone_id="America/Los_Angeles",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-first-run",
                "--no-default-browser-check",
            ],
            ignore_default_args=["--enable-automation"],
        )

        self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        self._page.set_default_timeout(30000)

        # Remove automation traces to appear as regular browser
        self._page.add_init_script("""
            // Hide webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });

            // Hide automation-related properties
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });

            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });

            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );

            // Add realistic Chrome properties
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
        """)

    def _save_session(self):
        """Save browser session for reuse."""
        # With persistent context, session is automatically saved to user_data_dir
        pass

    def close(self):
        """Close the browser."""
        if self._context:
            self._context.close()
        if hasattr(self, '_playwright'):
            self._playwright.stop()
        self._page = None
        self._context = None
        self._browser = None

    def login(self, username: str, password: str) -> bool:
        """Log in to X.com with username and password."""
        self._ensure_browser()

        try:
            # Go to login page
            self._page.goto("https://x.com/i/flow/login", wait_until="networkidle")
            time.sleep(2)

            # Enter username
            username_input = self._page.locator('input[autocomplete="username"]')
            username_input.wait_for(state="visible", timeout=10000)
            username_input.fill(username)

            # Click next
            self._page.locator('text="Next"').click()
            time.sleep(2)

            # Check if we need to enter email/phone (unusual activity check)
            unusual_check = self._page.locator('input[data-testid="ocfEnterTextTextInput"]')
            if unusual_check.is_visible():
                # This is asking for email or phone verification
                raise Exception(
                    "X.com is asking for additional verification. "
                    "Please log in manually first using: xterm login --manual"
                )

            # Enter password
            password_input = self._page.locator('input[type="password"]')
            password_input.wait_for(state="visible", timeout=10000)
            password_input.fill(password)

            # Click login
            self._page.locator('button[data-testid="LoginForm_Login_Button"]').click()
            time.sleep(3)

            # Wait for home page or check for errors
            try:
                self._page.wait_for_url("**/home", timeout=15000)
                self._save_session()
                return True
            except Exception:
                # Check for error messages
                error = self._page.locator('[data-testid="toast"]')
                if error.is_visible():
                    raise Exception(f"Login failed: {error.text_content()}")
                raise Exception("Login failed - please check your credentials")

        except Exception as e:
            raise Exception(f"Login error: {e}")

    def login_manual(self) -> bool:
        """Open browser for manual login. Auto-detects when login is complete."""
        # Use non-headless mode for manual login
        old_headless = self.headless
        self.headless = False

        try:
            self._ensure_browser()
            self._page.goto("https://x.com/login", wait_until="networkidle")

            print("\n" + "=" * 60)
            print("Login Mode")
            print("=" * 60)
            print("\nA browser window has opened. Please:")
            print("1. Log in to your X.com account")
            print("2. Complete any 2FA or verification if prompted")
            print("\nWaiting for login to complete...")

            # Poll until we detect successful login (redirected to home or timeline)
            max_wait_seconds = 300  # 5 minutes max
            poll_interval = 1  # Check every second
            waited = 0

            while waited < max_wait_seconds:
                time.sleep(poll_interval)
                waited += poll_interval

                current_url = self._page.url

                # Check if we've reached the home timeline or main feed
                if "/home" in current_url:
                    # Double-check by looking for timeline elements
                    try:
                        timeline = self._page.locator('[data-testid="primaryColumn"]')
                        if timeline.is_visible():
                            self._save_session()
                            print("\nLogin detected! Session saved.")
                            return True
                    except Exception:
                        pass

                # Also check if we're on the main x.com page with logged-in state
                if current_url == "https://x.com/" or current_url == "https://x.com":
                    try:
                        # Check for compose tweet button (only visible when logged in)
                        compose_btn = self._page.locator('[data-testid="SideNav_NewTweet_Button"]')
                        if compose_btn.is_visible():
                            self._save_session()
                            print("\nLogin detected! Session saved.")
                            return True
                    except Exception:
                        pass

            raise Exception("Login timed out. Please try again.")

        finally:
            self.headless = old_headless

    def is_logged_in(self) -> bool:
        """Check if we have a valid session."""
        self._ensure_browser()

        try:
            self._page.goto("https://x.com/home", wait_until="networkidle", timeout=15000)
            time.sleep(2)

            # Check if we're redirected to login
            if "login" in self._page.url.lower():
                return False

            # Check for home timeline elements
            timeline = self._page.locator('[data-testid="primaryColumn"]')
            return timeline.is_visible()

        except Exception:
            return False

    def verify_credentials(self) -> User:
        """Verify login and return the authenticated user."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        try:
            # Go to profile to get user info
            self._page.goto("https://x.com/settings/account", wait_until="networkidle")
            time.sleep(2)

            # Get username from the page
            username_elem = self._page.locator('a[href*="/settings/screen_name"]')
            if username_elem.is_visible():
                username_text = username_elem.text_content()
                # Extract @username
                match = re.search(r'@(\w+)', username_text)
                username = match.group(1) if match else "unknown"
            else:
                username = "unknown"

            # Get display name
            self._page.goto(f"https://x.com/{username}", wait_until="networkidle")
            time.sleep(2)

            name_elem = self._page.locator('[data-testid="UserName"]')
            name = username
            if name_elem.is_visible():
                name_text = name_elem.text_content()
                # Name is before the @
                name = name_text.split('@')[0].strip() if '@' in name_text else name_text

            # Get follower counts
            followers = 0
            following = 0

            followers_link = self._page.locator(f'a[href="/{username}/verified_followers"]')
            if followers_link.is_visible():
                text = followers_link.text_content()
                followers = self._parse_count(text)

            following_link = self._page.locator(f'a[href="/{username}/following"]')
            if following_link.is_visible():
                text = following_link.text_content()
                following = self._parse_count(text)

            self._user = User(
                id=username,
                username=username,
                name=name,
                verified=False,  # Hard to detect reliably
                followers_count=followers,
                following_count=following,
                tweet_count=0,
            )
            return self._user

        except Exception as e:
            raise Exception(f"Failed to get user info: {e}")

    def _parse_count(self, text: str) -> int:
        """Parse follower/following count from text like '1.5K Followers'."""
        if not text:
            return 0
        # Extract number
        match = re.search(r'([\d,.]+)\s*([KMB])?', text.replace(',', ''))
        if not match:
            return 0

        num = float(match.group(1))
        suffix = match.group(2)

        if suffix == 'K':
            num *= 1000
        elif suffix == 'M':
            num *= 1000000
        elif suffix == 'B':
            num *= 1000000000

        return int(num)

    def _parse_tweet(self, tweet_elem) -> Optional[Tweet]:
        """Parse a tweet element into a Tweet object."""
        try:
            # Get tweet article
            article = tweet_elem.locator('article[data-testid="tweet"]').first

            if not article.is_visible():
                return None

            # Get author info
            user_name_elem = article.locator('[data-testid="User-Name"]').first
            user_text = user_name_elem.text_content() if user_name_elem.is_visible() else ""

            # Parse name and username
            parts = user_text.split('@')
            name = parts[0].strip() if parts else "Unknown"
            # Clean up name - remove verified badge text etc
            name = re.sub(r'[·•].*', '', name).strip()

            username_match = re.search(r'@(\w+)', user_text)
            username = username_match.group(1) if username_match else "unknown"

            # Get tweet text
            text_elem = article.locator('[data-testid="tweetText"]').first
            text = text_elem.text_content() if text_elem.is_visible() else ""

            # Get tweet link to extract ID
            tweet_link = article.locator('a[href*="/status/"]').first
            tweet_id = "0"
            if tweet_link.is_visible():
                href = tweet_link.get_attribute('href')
                match = re.search(r'/status/(\d+)', href)
                if match:
                    tweet_id = match.group(1)

            # Get time
            time_elem = article.locator('time').first
            created_at = datetime.now()
            if time_elem.is_visible():
                dt_str = time_elem.get_attribute('datetime')
                if dt_str:
                    try:
                        created_at = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                    except ValueError:
                        pass

            # Get engagement counts
            like_count = 0
            repost_count = 0
            reply_count = 0

            # Like button
            like_btn = article.locator('[data-testid="like"]').first
            if like_btn.is_visible():
                like_text = like_btn.text_content()
                like_count = self._parse_count(like_text)

            # Repost button
            repost_btn = article.locator('[data-testid="retweet"]').first
            if repost_btn.is_visible():
                repost_text = repost_btn.text_content()
                repost_count = self._parse_count(repost_text)

            # Reply button
            reply_btn = article.locator('[data-testid="reply"]').first
            if reply_btn.is_visible():
                reply_text = reply_btn.text_content()
                reply_count = self._parse_count(reply_text)

            author = User(
                id=username,
                username=username,
                name=name,
                verified='verified' in user_text.lower() or 'blue' in user_text.lower(),
            )

            # Get media/images
            media_urls = []
            try:
                # Find images in tweet
                images = article.locator('[data-testid="tweetPhoto"] img').all()
                for img in images:
                    src = img.get_attribute('src')
                    if src and 'pbs.twimg.com/media' in src:
                        # Get higher quality version
                        if '?' in src:
                            src = src.split('?')[0] + '?format=jpg&name=medium'
                        media_urls.append(src)
            except Exception:
                pass  # Ignore errors when parsing media

            return Tweet(
                id=tweet_id,
                text=text,
                author=author,
                created_at=created_at,
                like_count=like_count,
                repost_count=repost_count,
                reply_count=reply_count,
                media_urls=media_urls,
            )

        except Exception as e:
            return None

    def _scroll_and_collect_tweets(self, limit: int = 20) -> List[Tweet]:
        """Scroll the page and collect tweets."""
        tweets = []
        seen_ids = set()
        scroll_attempts = 0
        max_scrolls = 10

        while len(tweets) < limit and scroll_attempts < max_scrolls:
            # Find all tweet containers
            tweet_elems = self._page.locator('[data-testid="cellInnerDiv"]').all()

            for elem in tweet_elems:
                if len(tweets) >= limit:
                    break

                tweet = self._parse_tweet(elem)
                if tweet and tweet.id not in seen_ids:
                    seen_ids.add(tweet.id)
                    tweets.append(tweet)

            if len(tweets) >= limit:
                break

            # Scroll down
            self._page.evaluate("window.scrollBy(0, 1000)")
            time.sleep(1)
            scroll_attempts += 1

        return tweets[:limit]

    def get_home_timeline(self, limit: int = 20) -> List[Tweet]:
        """Get the home timeline."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._page.goto("https://x.com/home", wait_until="networkidle")
        time.sleep(2)

        return self._scroll_and_collect_tweets(limit)

    def get_user_timeline(self, username: str, limit: int = 20) -> List[Tweet]:
        """Get a user's timeline."""
        self._ensure_browser()

        # Remove @ if present
        username = username.lstrip('@')

        self._page.goto(f"https://x.com/{username}", wait_until="networkidle")
        time.sleep(2)

        # Check if user exists
        not_found = self._page.locator('text="This account doesn\'t exist"')
        if not_found.is_visible():
            raise Exception(f"User @{username} not found")

        return self._scroll_and_collect_tweets(limit)

    def get_mentions(self, limit: int = 20) -> List[Tweet]:
        """Get mentions/notifications."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._page.goto("https://x.com/notifications/mentions", wait_until="networkidle")
        time.sleep(2)

        return self._scroll_and_collect_tweets(limit)

    def get_thread(self, tweet_id: str) -> List[Tweet]:
        """Get a tweet thread."""
        self._ensure_browser()

        # Handle URLs
        if '/' in tweet_id:
            match = re.search(r'/status/(\d+)', tweet_id)
            if match:
                tweet_id = match.group(1)

        # We need to find the tweet URL - try searching for it
        self._page.goto(f"https://x.com/search?q=id%3A{tweet_id}&src=typed_query", wait_until="networkidle")
        time.sleep(2)

        # Click on the tweet to go to thread view
        tweet_link = self._page.locator(f'a[href*="/status/{tweet_id}"]').first
        if tweet_link.is_visible():
            tweet_link.click()
            time.sleep(2)

        return self._scroll_and_collect_tweets(20)

    def post_tweet(self, text: str, image_paths: Optional[List[str]] = None) -> Tweet:
        """Post a new tweet with optional images.

        Args:
            text: The tweet text
            image_paths: Optional list of image file paths to attach (max 4)
        """
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        # Validate images if provided
        if image_paths:
            image_paths = self._validate_images(image_paths)

        self._page.goto("https://x.com/compose/tweet", wait_until="networkidle")
        time.sleep(2)

        # Find the compose box
        compose_box = self._page.locator('[data-testid="tweetTextarea_0"]')
        compose_box.wait_for(state="visible", timeout=10000)
        compose_box.fill(text)

        time.sleep(1)

        # Upload images if provided
        if image_paths:
            self._upload_images(image_paths)

        # Click post button
        post_button = self._page.locator('[data-testid="tweetButton"]')
        post_button.click()

        time.sleep(3)

        # Return a tweet object (we don't have the real ID yet)
        return Tweet(
            id=str(int(time.time() * 1000)),
            text=text,
            author=self._user or User(id="me", username="me", name="Me"),
            created_at=datetime.now(),
            media_urls=image_paths or [],
        )

    def _validate_images(self, image_paths: List[str]) -> List[str]:
        """Validate image files before upload.

        Args:
            image_paths: List of image file paths

        Returns:
            List of validated absolute paths

        Raises:
            Exception: If validation fails
        """
        if len(image_paths) > 4:
            raise Exception("Maximum 4 images allowed per tweet")

        validated = []
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}

        for path in image_paths:
            # Convert to Path object for easier handling
            img_path = Path(path).expanduser().resolve()

            # Check if file exists
            if not img_path.exists():
                raise Exception(f"Image not found: {path}")

            # Check if it's a file (not a directory)
            if not img_path.is_file():
                raise Exception(f"Not a file: {path}")

            # Check if we have read permission
            if not os.access(img_path, os.R_OK):
                raise Exception(f"Cannot read image (permission denied): {path}")

            # Check file extension
            ext = img_path.suffix.lower()
            if ext not in allowed_extensions:
                raise Exception(
                    f"Unsupported image format '{ext}': {path}\n"
                    f"Supported formats: {', '.join(allowed_extensions)}"
                )

            # Check file size (X.com limit is ~5MB for images, 15MB for GIFs)
            max_size = 15 * 1024 * 1024 if ext == '.gif' else 5 * 1024 * 1024
            file_size = img_path.stat().st_size
            if file_size > max_size:
                max_mb = max_size / (1024 * 1024)
                raise Exception(f"Image too large (max {max_mb:.0f}MB): {path}")

            if file_size == 0:
                raise Exception(f"Image file is empty: {path}")

            validated.append(str(img_path))

        return validated

    def _upload_images(self, image_paths: List[str]) -> None:
        """Upload images to the tweet compose box.

        Args:
            image_paths: List of validated image file paths
        """
        # Find the file input element (hidden input for media upload)
        # X.com uses an input[type="file"] that accepts multiple files
        file_input = self._page.locator('input[data-testid="fileInput"]')

        # Upload all images at once
        file_input.set_input_files(image_paths)

        # Wait for images to upload and show previews
        time.sleep(2)

        # Verify images were attached by checking for image previews
        for i in range(len(image_paths)):
            try:
                # Wait for each image preview to appear
                preview = self._page.locator(f'[data-testid="attachments"] img').nth(i)
                preview.wait_for(state="visible", timeout=10000)
            except Exception:
                raise Exception(f"Failed to upload image {i + 1}. Please try again.")

    def reply_to_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Reply to a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        # Handle URLs
        if '/' in tweet_id:
            # Extract username and tweet ID from URL
            match = re.search(r'x\.com/(\w+)/status/(\d+)', tweet_id)
            if match:
                username = match.group(1)
                tweet_id = match.group(2)
                self._page.goto(f"https://x.com/{username}/status/{tweet_id}", wait_until="networkidle")
            else:
                raise Exception("Invalid tweet URL")
        else:
            # Search for the tweet
            self._page.goto(f"https://x.com/search?q=id%3A{tweet_id}", wait_until="networkidle")
            tweet_link = self._page.locator(f'a[href*="/status/{tweet_id}"]').first
            if tweet_link.is_visible():
                tweet_link.click()

        time.sleep(2)

        # Click reply button
        reply_button = self._page.locator('[data-testid="reply"]').first
        reply_button.click()
        time.sleep(1)

        # Fill in reply
        compose_box = self._page.locator('[data-testid="tweetTextarea_0"]')
        compose_box.wait_for(state="visible", timeout=10000)
        compose_box.fill(text)

        time.sleep(1)

        # Click post
        post_button = self._page.locator('[data-testid="tweetButton"]')
        post_button.click()

        time.sleep(3)

        return Tweet(
            id=str(int(time.time() * 1000)),
            text=text,
            author=self._user or User(id="me", username="me", name="Me"),
            created_at=datetime.now(),
            is_reply=True,
            reply_to_id=tweet_id,
        )

    def _navigate_to_tweet(self, tweet_id: str):
        """Navigate to a specific tweet."""
        if '/' in tweet_id:
            # It's a URL
            if 'x.com' in tweet_id or 'twitter.com' in tweet_id:
                self._page.goto(tweet_id, wait_until="networkidle")
            else:
                match = re.search(r'/status/(\d+)', tweet_id)
                if match:
                    tweet_id = match.group(1)

        if '/' not in tweet_id:
            # Search for the tweet by ID
            self._page.goto(f"https://x.com/search?q=id%3A{tweet_id}", wait_until="networkidle")
            time.sleep(2)
            tweet_link = self._page.locator(f'a[href*="/status/{tweet_id}"]').first
            if tweet_link.is_visible():
                tweet_link.click()
                time.sleep(2)

    def like_tweet(self, tweet_id: str) -> None:
        """Like a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._navigate_to_tweet(tweet_id)

        like_button = self._page.locator('[data-testid="like"]').first
        if like_button.is_visible():
            like_button.click()
            time.sleep(1)
        else:
            # Already liked? Check for unlike button
            unlike_button = self._page.locator('[data-testid="unlike"]').first
            if unlike_button.is_visible():
                pass  # Already liked
            else:
                raise Exception("Could not find like button")

    def unlike_tweet(self, tweet_id: str) -> None:
        """Unlike a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._navigate_to_tweet(tweet_id)

        unlike_button = self._page.locator('[data-testid="unlike"]').first
        if unlike_button.is_visible():
            unlike_button.click()
            time.sleep(1)
        else:
            # Not liked yet
            pass

    def repost_tweet(self, tweet_id: str) -> None:
        """Repost (retweet) a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._navigate_to_tweet(tweet_id)

        retweet_button = self._page.locator('[data-testid="retweet"]').first
        if retweet_button.is_visible():
            retweet_button.click()
            time.sleep(1)

            # Click "Repost" in the menu
            repost_option = self._page.locator('[data-testid="retweetConfirm"]')
            if repost_option.is_visible():
                repost_option.click()
                time.sleep(1)

    def quote_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Quote a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._navigate_to_tweet(tweet_id)

        retweet_button = self._page.locator('[data-testid="retweet"]').first
        if retweet_button.is_visible():
            retweet_button.click()
            time.sleep(1)

            # Click "Quote" in the menu
            quote_option = self._page.locator('text="Quote"')
            if quote_option.is_visible():
                quote_option.click()
                time.sleep(2)

                # Fill in quote text
                compose_box = self._page.locator('[data-testid="tweetTextarea_0"]')
                compose_box.fill(text)

                time.sleep(1)

                # Post
                post_button = self._page.locator('[data-testid="tweetButton"]')
                post_button.click()

                time.sleep(3)

        return Tweet(
            id=str(int(time.time() * 1000)),
            text=text,
            author=self._user or User(id="me", username="me", name="Me"),
            created_at=datetime.now(),
            is_quote=True,
        )

    def delete_tweet(self, tweet_id: str) -> None:
        """Delete a tweet."""
        self._ensure_browser()

        if not self.is_logged_in():
            raise Exception("Not logged in. Use 'xterm login' first.")

        self._navigate_to_tweet(tweet_id)

        # Click the more menu (three dots)
        more_button = self._page.locator('[data-testid="caret"]').first
        if more_button.is_visible():
            more_button.click()
            time.sleep(1)

            # Click delete
            delete_option = self._page.locator('text="Delete"')
            if delete_option.is_visible():
                delete_option.click()
                time.sleep(1)

                # Confirm delete
                confirm_button = self._page.locator('[data-testid="confirmationSheetConfirm"]')
                if confirm_button.is_visible():
                    confirm_button.click()
                    time.sleep(2)

    def search_tweets(self, query: str, from_user: Optional[str] = None, limit: int = 20) -> List[Tweet]:
        """Search for tweets."""
        self._ensure_browser()

        search_query = query
        if from_user:
            search_query = f"from:{from_user} {query}"

        # URL encode the query
        import urllib.parse
        encoded_query = urllib.parse.quote(search_query)

        self._page.goto(f"https://x.com/search?q={encoded_query}&src=typed_query&f=live", wait_until="networkidle")
        time.sleep(2)

        return self._scroll_and_collect_tweets(limit)


def get_browser_client(headless: bool = True) -> BrowserXClient:
    """Get a browser-based X.com client."""
    return BrowserXClient(headless=headless)

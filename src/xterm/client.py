"""
X.com API client for xterm.

This module provides the core API client abstraction for interacting with X.com.
It includes:
    - User and Tweet data models
    - Abstract XClient base class defining the API interface
    - MockXClient for testing and demo purposes
    - RealXClient for actual API access via OAuth 1.0a
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from xterm.config import get_config, Config, ConfigError


@dataclass
class User:
    """
    Represents an X.com user profile.

    Attributes:
        id: Unique user identifier
        username: Handle without @ prefix (e.g., "elonmusk")
        name: Display name
        verified: Whether the user has a verification badge
        followers_count: Number of followers
        following_count: Number of accounts following
        tweet_count: Total number of tweets
    """
    id: str
    username: str
    name: str
    verified: bool = False
    followers_count: int = 0
    following_count: int = 0
    tweet_count: int = 0


@dataclass
class Tweet:
    """
    Represents a tweet/post on X.com.

    Attributes:
        id: Unique tweet identifier
        text: Tweet content
        author: User who posted the tweet
        created_at: When the tweet was posted
        like_count: Number of likes
        repost_count: Number of reposts (retweets)
        reply_count: Number of replies
        quote_count: Number of quote tweets
        is_reply: Whether this tweet is a reply
        reply_to_id: ID of the tweet being replied to (if is_reply)
        is_quote: Whether this tweet quotes another
        quoted_tweet: The quoted tweet (if is_quote)
        media_urls: URLs of attached images/videos
    """
    id: str
    text: str
    author: User
    created_at: datetime
    like_count: int = 0
    repost_count: int = 0
    reply_count: int = 0
    quote_count: int = 0
    is_reply: bool = False
    reply_to_id: Optional[str] = None
    is_quote: bool = False
    quoted_tweet: Optional["Tweet"] = None
    media_urls: List[str] = field(default_factory=list)


class XClient(ABC):
    """
    Abstract base class for X.com API clients.

    This defines the interface that all client implementations must follow.
    Subclasses include MockXClient (for testing) and RealXClient (for actual API).
    """

    @abstractmethod
    def verify_credentials(self) -> User:
        """Verify credentials and return the authenticated user."""
        pass

    @abstractmethod
    def get_home_timeline(self, limit: int = 20) -> List[Tweet]:
        """Get the home timeline."""
        pass

    @abstractmethod
    def get_user_timeline(self, username: str, limit: int = 20) -> List[Tweet]:
        """Get a user's timeline."""
        pass

    @abstractmethod
    def get_mentions(self, limit: int = 20) -> List[Tweet]:
        """Get mentions of the authenticated user."""
        pass

    @abstractmethod
    def get_thread(self, tweet_id: str) -> List[Tweet]:
        """Get a tweet thread."""
        pass

    @abstractmethod
    def post_tweet(self, text: str, image_paths: Optional[List[str]] = None) -> Tweet:
        """Post a new tweet with optional images."""
        pass

    @abstractmethod
    def reply_to_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Reply to a tweet."""
        pass

    @abstractmethod
    def like_tweet(self, tweet_id: str) -> None:
        """Like a tweet."""
        pass

    @abstractmethod
    def unlike_tweet(self, tweet_id: str) -> None:
        """Unlike a tweet."""
        pass

    @abstractmethod
    def repost_tweet(self, tweet_id: str) -> None:
        """Repost (retweet) a tweet."""
        pass

    @abstractmethod
    def quote_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Quote a tweet."""
        pass

    @abstractmethod
    def delete_tweet(self, tweet_id: str) -> None:
        """Delete a tweet."""
        pass

    @abstractmethod
    def search_tweets(self, query: str, from_user: Optional[str] = None, limit: int = 20) -> List[Tweet]:
        """Search for tweets."""
        pass


class MockXClient(XClient):
    """
    Mock client for testing and demo purposes.

    Returns realistic-looking sample data without making actual API calls.
    Use the --mock flag to enable this client for testing.
    """

    def __init__(self):
        self._mock_user = User(
            id="123456789",
            username="testuser",
            name="Test User",
            verified=False,
            followers_count=1234,
            following_count=567,
            tweet_count=890,
        )
        self._mock_users = {
            "elonmusk": User(
                id="44196397",
                username="elonmusk",
                name="Elon Musk",
                verified=True,
                followers_count=150000000,
                following_count=500,
                tweet_count=30000,
            ),
            "jack": User(
                id="12",
                username="jack",
                name="jack",
                verified=True,
                followers_count=6500000,
                following_count=4500,
                tweet_count=28000,
            ),
            "testuser": self._mock_user,
        }

    def _generate_mock_tweets(self, count: int, author: Optional[User] = None) -> List[Tweet]:
        """Generate mock tweets for testing."""
        tweets = []
        base_time = datetime.now()

        sample_texts = [
            "Just shipped a new feature! 🚀 The team has been working hard on this for weeks.",
            "Thinking about the future of technology and how it will shape our lives.",
            "Great meeting today with the team. Exciting things are coming!",
            "Sometimes the simplest solution is the best solution.",
            "Working on something big. Stay tuned for announcements!",
            "The best way to predict the future is to create it.",
            "Learning new things every day. Never stop growing.",
            "Grateful for this amazing community. Thank you all for your support!",
            "Code review tip: always explain the 'why', not just the 'what'.",
            "Beautiful day to build something great.",
        ]

        # Sample images for some tweets (using placeholder images)
        sample_images = [
            ["https://picsum.photos/400/300"],  # Tweet 0 has 1 image
            [],  # Tweet 1 has no images
            ["https://picsum.photos/400/250", "https://picsum.photos/350/300"],  # Tweet 2 has 2 images
            [],
            ["https://picsum.photos/500/400"],  # Tweet 4 has 1 image
            [],
            [],
            ["https://picsum.photos/450/350"],  # Tweet 7 has 1 image
            [],
            [],
        ]

        for i in range(count):
            author_to_use = author or list(self._mock_users.values())[i % len(self._mock_users)]
            tweets.append(Tweet(
                id=str(1000000000 + i),
                text=sample_texts[i % len(sample_texts)],
                author=author_to_use,
                created_at=datetime.fromtimestamp(base_time.timestamp() - i * 3600),
                like_count=(i + 1) * 10,
                repost_count=(i + 1) * 2,
                reply_count=(i + 1) * 5,
                quote_count=i,
                media_urls=sample_images[i % len(sample_images)],
            ))

        return tweets

    def verify_credentials(self) -> User:
        """Verify credentials and return the authenticated user."""
        return self._mock_user

    def get_home_timeline(self, limit: int = 20) -> List[Tweet]:
        """Get the home timeline."""
        return self._generate_mock_tweets(min(limit, 20))

    def get_user_timeline(self, username: str, limit: int = 20) -> List[Tweet]:
        """Get a user's timeline."""
        user = self._mock_users.get(username.lower())
        if not user:
            user = User(
                id=str(hash(username) % 1000000000),
                username=username,
                name=username.title(),
                verified=False,
                followers_count=100,
                following_count=50,
                tweet_count=25,
            )
        return self._generate_mock_tweets(min(limit, 20), author=user)

    def get_mentions(self, limit: int = 20) -> List[Tweet]:
        """Get mentions of the authenticated user."""
        tweets = self._generate_mock_tweets(min(limit, 10))
        for tweet in tweets:
            tweet.text = f"@{self._mock_user.username} " + tweet.text
        return tweets

    def get_thread(self, tweet_id: str) -> List[Tweet]:
        """Get a tweet thread."""
        return self._generate_mock_tweets(5)

    def post_tweet(self, text: str, image_paths: Optional[List[str]] = None) -> Tweet:
        """Post a new tweet with optional images."""
        return Tweet(
            id=str(int(time.time() * 1000)),
            text=text,
            author=self._mock_user,
            created_at=datetime.now(),
            like_count=0,
            repost_count=0,
            reply_count=0,
            quote_count=0,
            media_urls=image_paths or [],
        )

    def reply_to_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Reply to a tweet."""
        tweet = self.post_tweet(text, None)
        tweet.is_reply = True
        tweet.reply_to_id = tweet_id
        return tweet

    def like_tweet(self, tweet_id: str) -> None:
        """Like a tweet."""
        pass  # Mock - no action needed

    def unlike_tweet(self, tweet_id: str) -> None:
        """Unlike a tweet."""
        pass  # Mock - no action needed

    def repost_tweet(self, tweet_id: str) -> None:
        """Repost (retweet) a tweet."""
        pass  # Mock - no action needed

    def quote_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Quote a tweet."""
        tweet = self.post_tweet(text)
        tweet.is_quote = True
        return tweet

    def delete_tweet(self, tweet_id: str) -> None:
        """Delete a tweet."""
        pass  # Mock - no action needed

    def search_tweets(self, query: str, from_user: Optional[str] = None, limit: int = 20) -> List[Tweet]:
        """Search for tweets."""
        tweets = self._generate_mock_tweets(min(limit, 20))
        # Add search query to make results look relevant
        for tweet in tweets:
            if query.lower() not in tweet.text.lower():
                tweet.text = f"{query}: {tweet.text}"
        return tweets


class RealXClient(XClient):
    """
    Real X.com API client using OAuth 1.0a.

    Requires valid API credentials configured via environment variables
    or config file. Uses the X.com API v2 for all operations.

    Args:
        config: Configuration object with API credentials
    """

    def __init__(self, config: Config):
        self.config = config
        self._session = None

    @property
    def session(self):
        """Get or create an authenticated session."""
        if self._session is None:
            try:
                from requests_oauthlib import OAuth1Session
            except ImportError:
                raise ImportError(
                    "requests-oauthlib is required for API access. "
                    "Install it with: pip install requests-oauthlib"
                )

            self._session = OAuth1Session(
                self.config.api_key,
                client_secret=self.config.api_secret,
                resource_owner_key=self.config.access_token,
                resource_owner_secret=self.config.access_token_secret,
            )
        return self._session

    def _make_request(self, method: str, endpoint: str, **kwargs):
        """Make an authenticated API request."""
        base_url = "https://api.twitter.com/2"
        url = f"{base_url}/{endpoint}"

        response = getattr(self.session, method)(url, **kwargs)

        if response.status_code == 429:
            raise Exception("Rate limit exceeded. Please wait and try again.")
        elif response.status_code == 401:
            raise Exception("Authentication failed. Please check your credentials.")
        elif response.status_code >= 400:
            try:
                error_data = response.json()
                error_msg = error_data.get("detail", error_data.get("title", "Unknown error"))
            except (ValueError, KeyError):
                error_msg = response.text
            raise Exception(f"API error ({response.status_code}): {error_msg}")

        return response.json()

    def _parse_user(self, data: dict) -> User:
        """Parse user data from API response."""
        return User(
            id=data.get("id", ""),
            username=data.get("username", ""),
            name=data.get("name", ""),
            verified=data.get("verified", False),
            followers_count=data.get("public_metrics", {}).get("followers_count", 0),
            following_count=data.get("public_metrics", {}).get("following_count", 0),
            tweet_count=data.get("public_metrics", {}).get("tweet_count", 0),
        )

    def _parse_tweet(self, data: dict, users_map: dict) -> Tweet:
        """Parse tweet data from API response."""
        author_id = data.get("author_id", "")
        author_data = users_map.get(author_id, {"id": author_id, "username": "unknown", "name": "Unknown"})

        created_at_str = data.get("created_at", "")
        try:
            created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
        except ValueError:
            created_at = datetime.now()

        metrics = data.get("public_metrics", {})

        return Tweet(
            id=data.get("id", ""),
            text=data.get("text", ""),
            author=self._parse_user(author_data),
            created_at=created_at,
            like_count=metrics.get("like_count", 0),
            repost_count=metrics.get("retweet_count", 0),
            reply_count=metrics.get("reply_count", 0),
            quote_count=metrics.get("quote_count", 0),
        )

    def verify_credentials(self) -> User:
        """Verify credentials and return the authenticated user."""
        data = self._make_request("get", "users/me", params={
            "user.fields": "id,name,username,verified,public_metrics"
        })
        return self._parse_user(data.get("data", {}))

    def get_home_timeline(self, limit: int = 20) -> List[Tweet]:
        """Get the home timeline."""
        # Get the authenticated user's ID first
        me = self.verify_credentials()

        data = self._make_request("get", f"users/{me.id}/timelines/reverse_chronological", params={
            "max_results": min(limit, 100),
            "tweet.fields": "id,text,author_id,created_at,public_metrics",
            "expansions": "author_id",
            "user.fields": "id,name,username,verified",
        })

        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user

        tweets = []
        for tweet_data in data.get("data", []):
            tweets.append(self._parse_tweet(tweet_data, users_map))

        return tweets

    def get_user_timeline(self, username: str, limit: int = 20) -> List[Tweet]:
        """Get a user's timeline."""
        # First, get the user ID from username
        user_data = self._make_request("get", f"users/by/username/{username}", params={
            "user.fields": "id,name,username,verified,public_metrics"
        })
        user_id = user_data.get("data", {}).get("id")

        if not user_id:
            raise Exception(f"User not found: @{username}")

        data = self._make_request("get", f"users/{user_id}/tweets", params={
            "max_results": min(limit, 100),
            "tweet.fields": "id,text,author_id,created_at,public_metrics",
            "expansions": "author_id",
            "user.fields": "id,name,username,verified",
        })

        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user

        tweets = []
        for tweet_data in data.get("data", []):
            tweets.append(self._parse_tweet(tweet_data, users_map))

        return tweets

    def get_mentions(self, limit: int = 20) -> List[Tweet]:
        """Get mentions of the authenticated user."""
        me = self.verify_credentials()

        data = self._make_request("get", f"users/{me.id}/mentions", params={
            "max_results": min(limit, 100),
            "tweet.fields": "id,text,author_id,created_at,public_metrics",
            "expansions": "author_id",
            "user.fields": "id,name,username,verified",
        })

        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user

        tweets = []
        for tweet_data in data.get("data", []):
            tweets.append(self._parse_tweet(tweet_data, users_map))

        return tweets

    def get_thread(self, tweet_id: str) -> List[Tweet]:
        """Get a tweet thread."""
        # Get the original tweet
        data = self._make_request("get", f"tweets/{tweet_id}", params={
            "tweet.fields": "id,text,author_id,created_at,public_metrics,conversation_id",
            "expansions": "author_id",
            "user.fields": "id,name,username,verified",
        })

        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user

        tweets = []
        tweet_data = data.get("data", {})
        if tweet_data:
            tweets.append(self._parse_tweet(tweet_data, users_map))

        return tweets

    def post_tweet(self, text: str, image_paths: Optional[List[str]] = None) -> Tweet:
        """Post a new tweet with optional images.

        Note: Image upload via API requires media upload endpoints which are not
        yet implemented. Use the browser client for image uploads.
        """
        if image_paths:
            raise NotImplementedError(
                "Image upload via API is not yet implemented. "
                "Use the browser client instead."
            )

        data = self._make_request("post", "tweets", json={"text": text})

        tweet_id = data.get("data", {}).get("id", "")
        me = self.verify_credentials()

        return Tweet(
            id=tweet_id,
            text=text,
            author=me,
            created_at=datetime.now(),
        )

    def reply_to_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Reply to a tweet."""
        data = self._make_request("post", "tweets", json={
            "text": text,
            "reply": {"in_reply_to_tweet_id": tweet_id}
        })

        new_tweet_id = data.get("data", {}).get("id", "")
        me = self.verify_credentials()

        return Tweet(
            id=new_tweet_id,
            text=text,
            author=me,
            created_at=datetime.now(),
            is_reply=True,
            reply_to_id=tweet_id,
        )

    def like_tweet(self, tweet_id: str) -> None:
        """Like a tweet."""
        me = self.verify_credentials()
        self._make_request("post", f"users/{me.id}/likes", json={"tweet_id": tweet_id})

    def unlike_tweet(self, tweet_id: str) -> None:
        """Unlike a tweet."""
        me = self.verify_credentials()
        self._make_request("delete", f"users/{me.id}/likes/{tweet_id}")

    def repost_tweet(self, tweet_id: str) -> None:
        """Repost (retweet) a tweet."""
        me = self.verify_credentials()
        self._make_request("post", f"users/{me.id}/retweets", json={"tweet_id": tweet_id})

    def quote_tweet(self, tweet_id: str, text: str) -> Tweet:
        """Quote a tweet."""
        data = self._make_request("post", "tweets", json={
            "text": text,
            "quote_tweet_id": tweet_id
        })

        new_tweet_id = data.get("data", {}).get("id", "")
        me = self.verify_credentials()

        return Tweet(
            id=new_tweet_id,
            text=text,
            author=me,
            created_at=datetime.now(),
            is_quote=True,
        )

    def delete_tweet(self, tweet_id: str) -> None:
        """Delete a tweet."""
        self._make_request("delete", f"tweets/{tweet_id}")

    def search_tweets(self, query: str, from_user: Optional[str] = None, limit: int = 20) -> List[Tweet]:
        """Search for tweets."""
        search_query = query
        if from_user:
            search_query = f"from:{from_user} {query}"

        data = self._make_request("get", "tweets/search/recent", params={
            "query": search_query,
            "max_results": min(limit, 100),
            "tweet.fields": "id,text,author_id,created_at,public_metrics",
            "expansions": "author_id",
            "user.fields": "id,name,username,verified",
        })

        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user

        tweets = []
        for tweet_data in data.get("data", []):
            tweets.append(self._parse_tweet(tweet_data, users_map))

        return tweets


def get_client(mock: bool = False) -> XClient:
    """
    Get an X.com API client instance.

    Args:
        mock: If True, returns a MockXClient for testing/demo.
              If False, returns a RealXClient using configured credentials.

    Returns:
        An XClient instance ready for API operations.

    Raises:
        ConfigError: If mock=False and no valid configuration is found.
    """
    if mock:
        return MockXClient()

    try:
        config = get_config()
        return RealXClient(config)
    except ConfigError:
        raise

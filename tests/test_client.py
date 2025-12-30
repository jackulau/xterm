"""Tests for the X.com API client."""

import pytest
from datetime import datetime

from xterm.client import (
    MockXClient,
    XClient,
    Tweet,
    User,
    get_client,
)
from xterm.config import ConfigError


class TestMockXClient:
    """Tests for the mock client."""

    def test_verify_credentials(self):
        """Mock client returns user on verify_credentials."""
        client = MockXClient()
        user = client.verify_credentials()

        assert isinstance(user, User)
        assert user.username == "testuser"
        assert user.name == "Test User"

    def test_get_home_timeline(self):
        """Mock client returns tweets for home timeline."""
        client = MockXClient()
        tweets = client.get_home_timeline(limit=5)

        assert len(tweets) == 5
        for tweet in tweets:
            assert isinstance(tweet, Tweet)
            assert tweet.text
            assert tweet.author

    def test_get_home_timeline_default_limit(self):
        """Mock client respects default limit."""
        client = MockXClient()
        tweets = client.get_home_timeline()

        assert len(tweets) <= 20

    def test_get_user_timeline(self):
        """Mock client returns tweets for user timeline."""
        client = MockXClient()
        tweets = client.get_user_timeline("elonmusk", limit=5)

        assert len(tweets) == 5
        for tweet in tweets:
            assert tweet.author.username == "elonmusk"

    def test_get_user_timeline_unknown_user(self):
        """Mock client creates user for unknown handles."""
        client = MockXClient()
        tweets = client.get_user_timeline("unknownuser123", limit=3)

        assert len(tweets) == 3
        for tweet in tweets:
            assert tweet.author.username == "unknownuser123"

    def test_get_mentions(self):
        """Mock client returns mentions."""
        client = MockXClient()
        mentions = client.get_mentions(limit=5)

        assert len(mentions) == 5
        for mention in mentions:
            assert "@testuser" in mention.text

    def test_get_thread(self):
        """Mock client returns thread."""
        client = MockXClient()
        thread = client.get_thread("123456")

        assert len(thread) > 0
        for tweet in thread:
            assert isinstance(tweet, Tweet)

    def test_post_tweet(self):
        """Mock client posts a tweet."""
        client = MockXClient()
        tweet = client.post_tweet("Hello world!")

        assert tweet.text == "Hello world!"
        assert tweet.author.username == "testuser"
        assert tweet.id
        assert isinstance(tweet.created_at, datetime)

    def test_reply_to_tweet(self):
        """Mock client replies to a tweet."""
        client = MockXClient()
        reply = client.reply_to_tweet("123456", "Nice!")

        assert reply.text == "Nice!"
        assert reply.is_reply is True
        assert reply.reply_to_id == "123456"

    def test_like_tweet(self):
        """Mock client likes a tweet without error."""
        client = MockXClient()
        # Should not raise
        client.like_tweet("123456")

    def test_unlike_tweet(self):
        """Mock client unlikes a tweet without error."""
        client = MockXClient()
        # Should not raise
        client.unlike_tweet("123456")

    def test_repost_tweet(self):
        """Mock client reposts a tweet without error."""
        client = MockXClient()
        # Should not raise
        client.repost_tweet("123456")

    def test_quote_tweet(self):
        """Mock client quotes a tweet."""
        client = MockXClient()
        quote = client.quote_tweet("123456", "Interesting!")

        assert quote.text == "Interesting!"
        assert quote.is_quote is True

    def test_delete_tweet(self):
        """Mock client deletes a tweet without error."""
        client = MockXClient()
        # Should not raise
        client.delete_tweet("123456")

    def test_search_tweets(self):
        """Mock client searches tweets."""
        client = MockXClient()
        results = client.search_tweets("python", limit=5)

        assert len(results) == 5
        for tweet in results:
            assert isinstance(tweet, Tweet)


class TestGetClient:
    """Tests for get_client function."""

    def test_get_mock_client(self):
        """get_client returns mock client when mock=True."""
        client = get_client(mock=True)
        assert isinstance(client, MockXClient)

    def test_get_real_client_without_config(self):
        """get_client raises ConfigError when no config is available."""
        # Clear any environment variables that might be set
        import os
        env_vars = [
            "X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET",
            "TWITTER_API_KEY", "TWITTER_API_SECRET", "TWITTER_ACCESS_TOKEN", "TWITTER_ACCESS_TOKEN_SECRET",
        ]
        saved = {}
        for var in env_vars:
            if var in os.environ:
                saved[var] = os.environ.pop(var)

        try:
            with pytest.raises(ConfigError):
                get_client(mock=False)
        finally:
            # Restore environment
            os.environ.update(saved)


class TestTweetDataclass:
    """Tests for Tweet dataclass."""

    def test_tweet_creation(self):
        """Tweet can be created with minimal fields."""
        user = User(id="1", username="test", name="Test")
        tweet = Tweet(
            id="123",
            text="Hello",
            author=user,
            created_at=datetime.now(),
        )

        assert tweet.id == "123"
        assert tweet.text == "Hello"
        assert tweet.like_count == 0  # default
        assert tweet.is_reply is False  # default


class TestUserDataclass:
    """Tests for User dataclass."""

    def test_user_creation(self):
        """User can be created with minimal fields."""
        user = User(id="1", username="test", name="Test")

        assert user.id == "1"
        assert user.username == "test"
        assert user.verified is False  # default
        assert user.followers_count == 0  # default

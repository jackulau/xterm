"""
xterm - A terminal-based X.com client.

This package provides a command-line interface for interacting with X.com
(formerly Twitter) directly from the terminal. It supports viewing timelines,
posting tweets, likes, reposts, and more.

Features:
    - View home timeline, user timelines, and mentions
    - Post tweets, replies, and quotes
    - Like, unlike, repost tweets
    - Search for tweets
    - Interactive TUI mode (requires textual)
    - Browser-based authentication using Playwright

Usage:
    xterm                     Launch interactive mode
    xterm login --manual      Log in via browser
    xterm timeline home       View your home timeline
    xterm --help              Show all available commands
"""

__version__ = "0.1.0"
__author__ = "xterm Contributors"

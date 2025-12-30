# X Terminal

```
██╗  ██╗    ████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ █████╗ ██╗
╚██╗██╔╝    ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗██║
 ╚███╔╝        ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║███████║██║
 ██╔██╗        ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██╔══██║██║
██╔╝ ██╗       ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██║  ██║███████╗
╚═╝  ╚═╝       ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝
```

A terminal-based client for X.com (formerly Twitter). Browse your timeline, post tweets, like, repost, and reply - all from your terminal!

## Features

- **No API keys required** - Log in with your regular X.com account
- **Session persistence** - Log in once, stay logged in across all terminal sessions
- **Interactive mode** - Navigate with keyboard shortcuts
- **Full functionality** - View timelines, post, like, repost, reply, search

## Installation

### Quick Install

```bash
./install.sh
```

That's it! The installer will:
- Install the `xterm` command globally
- Set up the browser automation
- Your session will persist in `~/.xterm/`

### Uninstall

```bash
./uninstall.sh
```

## Quick Start

```bash
# Step 1: Log in (opens browser window - only needed once)
xterm login --manual

# Step 2: Launch interactive mode
xterm
```

Use arrow keys to navigate, press Enter for actions menu.

## Interactive Mode

Run `xterm` with no arguments:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Tweet 1 of 20  │  Home Timeline
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Elon Musk ✓
  @elonmusk

  Just shipped a new feature! 🚀

  ♡ 1.2K  ⟲ 234  ↩ 89

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  [←] Prev   [→] Next   [Enter] Actions   [q] Quit
```

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `→` / `j` | Next tweet |
| `←` / `k` | Previous tweet |
| `Enter` | Actions menu (like, repost, reply, open in browser) |
| `h` | Home timeline |
| `m` | Mentions |
| `s` | Search |
| `u` | View user profile |
| `n` | New tweet |
| `r` | Refresh |
| `q` | Quit |

## CLI Commands

```bash
# Login (first time only)
xterm login --manual

# View timelines
xterm timeline home
xterm timeline user elonmusk

# Post a tweet
xterm tweet "Hello from X Terminal!"

# Interact with tweets
xterm like <tweet_id_or_url>
xterm reply <tweet_id_or_url> "Great post!"
xterm repost <tweet_id_or_url>

# Search
xterm search "python programming"

# View mentions
xterm mentions

# Check login status
xterm auth status

# Logout
xterm logout
```

## Session Persistence

Your login session is automatically saved to `~/.xterm/browser_data/`. This means:

- **Log in once** - Your session persists across terminal sessions
- **Works in any terminal** - Open a new tab/window and you're still logged in
- **Survives restarts** - Close your terminal, reboot, and you're still logged in

To clear your session:
```bash
xterm logout
```

## How It Works

X Terminal uses browser automation (Playwright) to interact with X.com:

1. **Login** - Browser opens, you log in normally (supports 2FA)
2. **Session saved** - Your session is stored in `~/.xterm/browser_data/`
3. **Headless operation** - Commands run invisibly in the background

## Troubleshooting

### "Not logged in" error
```bash
xterm login --manual
```

### Session expired
```bash
xterm logout
xterm login --manual
```

### X.com security check
Use manual login to complete any verification:
```bash
xterm login --manual
```

## Requirements

- Python 3.9+
- Chrome browser (installed automatically by the installer)

## License

MIT License

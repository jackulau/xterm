"""
Terminal image display for xterm.

This module provides image display capabilities for various terminal types.
It automatically detects the terminal and uses the best available method:

Supported terminals:
    - iTerm2 (inline images protocol)
    - Kitty (graphics protocol)
    - Terminals with chafa installed
    - Terminals with catimg installed
    - Any terminal (ASCII art fallback via Pillow)
"""

import base64
import io
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional
from urllib.request import urlopen


def detect_terminal() -> str:
    """
    Detect the terminal type for image display.

    Returns:
        One of: "iterm2", "kitty", "wezterm", "chafa", "catimg", or "ascii"
    """
    term_program = os.environ.get("TERM_PROGRAM", "")
    term = os.environ.get("TERM", "")

    if term_program == "iTerm.app":
        return "iterm2"
    elif term_program == "WezTerm":
        return "wezterm"
    elif "kitty" in term.lower() or os.environ.get("KITTY_WINDOW_ID"):
        return "kitty"
    elif shutil.which("chafa"):
        return "chafa"
    elif shutil.which("catimg"):
        return "catimg"
    else:
        return "ascii"


def download_image(url: str) -> Optional[bytes]:
    """Download image from URL."""
    try:
        with urlopen(url, timeout=10) as response:
            return response.read()
    except Exception as e:
        return None


def display_image_iterm2(image_data: bytes, width: int = 40) -> bool:
    """Display image using iTerm2 inline images protocol."""
    try:
        b64_data = base64.b64encode(image_data).decode("ascii")
        # iTerm2 inline image escape sequence
        osc = f"\033]1337;File=inline=1;width={width}:{b64_data}\a"
        sys.stdout.write(osc)
        sys.stdout.flush()
        return True
    except Exception:
        return False


def display_image_kitty(image_data: bytes, width: int = 40) -> bool:
    """Display image using Kitty graphics protocol."""
    try:
        b64_data = base64.b64encode(image_data).decode("ascii")

        # Kitty graphics protocol - chunk the data
        chunk_size = 4096
        chunks = [b64_data[i:i + chunk_size] for i in range(0, len(b64_data), chunk_size)]

        for i, chunk in enumerate(chunks):
            m = 1 if i < len(chunks) - 1 else 0  # more chunks coming?
            if i == 0:
                # First chunk includes format and action
                sys.stdout.write(f"\033_Ga=T,f=100,m={m};{chunk}\033\\")
            else:
                sys.stdout.write(f"\033_Gm={m};{chunk}\033\\")

        sys.stdout.write("\n")
        sys.stdout.flush()
        return True
    except Exception:
        return False


def display_image_chafa(image_data: bytes, width: int = 40) -> bool:
    """Display image using chafa (works in most terminals)."""
    try:
        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_data)
            temp_path = f.name

        try:
            result = subprocess.run(
                ["chafa", "--size", f"{width}x", temp_path],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                print(result.stdout)
                return True
        finally:
            os.unlink(temp_path)

        return False
    except Exception:
        return False


def display_image_catimg(image_data: bytes, width: int = 40) -> bool:
    """Display image using catimg."""
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_data)
            temp_path = f.name

        try:
            result = subprocess.run(
                ["catimg", "-w", str(width * 2), temp_path],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                print(result.stdout)
                return True
        finally:
            os.unlink(temp_path)

        return False
    except Exception:
        return False


def display_image_ascii(image_data: bytes, width: int = 40) -> bool:
    """Display image as ASCII art (fallback)."""
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(image_data))

        # Resize
        aspect_ratio = img.height / img.width
        new_height = int(width * aspect_ratio * 0.5)  # Terminal chars are taller
        img = img.resize((width, new_height))

        # Convert to grayscale
        img = img.convert("L")

        # ASCII characters from dark to light
        chars = " .:-=+*#%@"

        # Convert pixels to ASCII
        pixels = list(img.getdata())
        ascii_img = ""
        for i, pixel in enumerate(pixels):
            if i > 0 and i % width == 0:
                ascii_img += "\n"
            char_index = int(pixel / 256 * len(chars))
            char_index = min(char_index, len(chars) - 1)
            ascii_img += chars[char_index]

        print(ascii_img)
        return True

    except ImportError:
        # PIL not available, show placeholder
        print(f"  [Image - install 'pillow' for ASCII preview]")
        return True
    except Exception:
        return False


def display_image(url: str, width: int = 40) -> bool:
    """Display an image from URL in the terminal.

    Automatically detects the best method for the current terminal.
    """
    # Download image
    image_data = download_image(url)
    if not image_data:
        print(f"  [Could not load image]")
        return False

    # Detect terminal and display
    terminal = detect_terminal()

    if terminal == "iterm2":
        return display_image_iterm2(image_data, width)
    elif terminal == "kitty":
        return display_image_kitty(image_data, width)
    elif terminal == "chafa":
        return display_image_chafa(image_data, width)
    elif terminal == "catimg":
        return display_image_catimg(image_data, width)
    else:
        return display_image_ascii(image_data, width)


def display_image_placeholder(count: int = 1) -> None:
    """Display a placeholder when images can't be shown."""
    if count == 1:
        print("  📷 [1 image attached]")
    else:
        print(f"  📷 [{count} images attached]")

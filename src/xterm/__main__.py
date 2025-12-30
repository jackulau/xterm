"""
Entry point for running xterm as a module.

This allows the package to be executed directly via:
    python -m xterm [command] [options]
"""

from xterm.cli import main

if __name__ == "__main__":
    main()

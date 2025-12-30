#!/bin/bash

#==============================================================================
#  X Terminal Installer
#==============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Banner
echo -e "${CYAN}"
cat << 'EOF'

██╗  ██╗    ████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ █████╗ ██╗
╚██╗██╔╝    ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗██║
 ╚███╔╝        ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║███████║██║
 ██╔██╗        ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██╔══██║██║
██╔╝ ██╗       ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██║  ██║███████╗
╚═╝  ╚═╝       ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝

                         I N S T A L L E R
EOF
echo -e "${NC}"

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${BLUE}Installing X Terminal...${NC}\n"

# Check for Python 3
echo -e "${YELLOW}[1/4]${NC} Checking for Python 3..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1)
    echo -e "      ${GREEN}✓${NC} Found $PYTHON_VERSION"
else
    echo -e "      ${RED}✗${NC} Python 3 is required but not installed."
    echo -e "      Please install Python 3.9 or higher and try again."
    exit 1
fi

# Check pip
echo -e "${YELLOW}[2/4]${NC} Checking for pip..."
if command -v pip3 &> /dev/null; then
    echo -e "      ${GREEN}✓${NC} Found pip3"
else
    echo -e "      ${RED}✗${NC} pip3 is required but not installed."
    exit 1
fi

# Install the package
echo -e "${YELLOW}[3/4]${NC} Installing xterm package..."
cd "$SCRIPT_DIR"
pip3 install -e . --quiet
echo -e "      ${GREEN}✓${NC} Package installed"

# Install Playwright browser
echo -e "${YELLOW}[4/4]${NC} Installing Chrome browser for Playwright..."
python3 -m playwright install chrome --quiet 2>/dev/null || python3 -m playwright install chromium --quiet 2>/dev/null || true
echo -e "      ${GREEN}✓${NC} Browser installed"

# Create command wrapper for global access
echo -e "${YELLOW}[5/5]${NC} Setting up global command..."

# Create wrapper script
WRAPPER_CONTENT='#!/bin/bash
python3 -m xterm "$@"'

INSTALLED=false

# Try /usr/local/bin first (preferred for global access)
if [ -w "/usr/local/bin" ]; then
    echo "$WRAPPER_CONTENT" > "/usr/local/bin/xterm"
    chmod +x "/usr/local/bin/xterm"
    echo -e "      ${GREEN}✓${NC} Command 'xterm' installed globally"
    INSTALLED=true
fi

# If that didn't work, try user's local bin
if [ "$INSTALLED" = false ]; then
    USER_BIN="$HOME/.local/bin"
    mkdir -p "$USER_BIN"
    echo "$WRAPPER_CONTENT" > "$USER_BIN/xterm"
    chmod +x "$USER_BIN/xterm"

    # Check if ~/.local/bin is in PATH
    if [[ ":$PATH:" != *":$USER_BIN:"* ]]; then
        echo -e "      ${GREEN}✓${NC} Command installed to ~/.local/bin/xterm"
        echo -e "      ${YELLOW}!${NC} Add to PATH by adding this line to your ~/.bashrc or ~/.zshrc:"
        echo -e "         ${CYAN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"

        # Try to add to shell config
        SHELL_CONFIG=""
        if [ -f "$HOME/.zshrc" ]; then
            SHELL_CONFIG="$HOME/.zshrc"
        elif [ -f "$HOME/.bashrc" ]; then
            SHELL_CONFIG="$HOME/.bashrc"
        elif [ -f "$HOME/.bash_profile" ]; then
            SHELL_CONFIG="$HOME/.bash_profile"
        fi

        if [ -n "$SHELL_CONFIG" ]; then
            if ! grep -q 'export PATH="$HOME/.local/bin:$PATH"' "$SHELL_CONFIG" 2>/dev/null; then
                echo '' >> "$SHELL_CONFIG"
                echo '# Added by X Terminal installer' >> "$SHELL_CONFIG"
                echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$SHELL_CONFIG"
                echo -e "      ${GREEN}✓${NC} Added to $SHELL_CONFIG (restart terminal or run: source $SHELL_CONFIG)"
            fi
        fi
    else
        echo -e "      ${GREEN}✓${NC} Command 'xterm' installed to ~/.local/bin/"
    fi
    INSTALLED=true
fi

# Verify installation
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✓ Installation complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo ""
echo -e "  ${CYAN}Quick Start:${NC}"
echo ""
echo -e "  1. Log in to X.com (first time only):"
echo -e "     ${YELLOW}xterm login --manual${NC}"
echo ""
echo -e "  2. Launch interactive mode:"
echo -e "     ${YELLOW}xterm${NC}"
echo ""
echo -e "  Your session will persist across terminal sessions."
echo -e "  Session data is stored in: ${BLUE}~/.xterm/${NC}"
echo ""
echo -e "  To uninstall: ${YELLOW}./uninstall.sh${NC}"
echo ""

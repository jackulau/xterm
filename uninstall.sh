#!/bin/bash

#==============================================================================
#  X Terminal Uninstaller
#==============================================================================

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

                        U N I N S T A L L E R
EOF
echo -e "${NC}"

echo -e "${BLUE}Uninstalling X Terminal...${NC}\n"

# Ask about session data
REMOVE_DATA="n"
if [ -d "$HOME/.xterm" ]; then
    echo -e "${YELLOW}Found session data in ~/.xterm/${NC}"
    read -p "Do you want to remove your saved session data? [y/N] " REMOVE_DATA
    REMOVE_DATA=${REMOVE_DATA:-n}
fi

# Remove command wrapper
echo -e "\n${YELLOW}[1/3]${NC} Removing command..."
REMOVED=false

# Check /usr/local/bin
if [ -f "/usr/local/bin/xterm" ]; then
    if [ -w "/usr/local/bin/xterm" ]; then
        rm "/usr/local/bin/xterm"
        REMOVED=true
    elif command -v sudo &> /dev/null; then
        sudo rm "/usr/local/bin/xterm" 2>/dev/null && REMOVED=true
    fi
fi

# Check ~/.local/bin
if [ -f "$HOME/.local/bin/xterm" ]; then
    rm "$HOME/.local/bin/xterm"
    REMOVED=true
fi

if [ "$REMOVED" = true ]; then
    echo -e "      ${GREEN}✓${NC} Command removed"
else
    echo -e "      ${BLUE}ℹ${NC} No command found to remove"
fi

# Uninstall the package
echo -e "${YELLOW}[2/3]${NC} Removing xterm package..."
pip3 uninstall xterm-cli -y --quiet 2>/dev/null || true
echo -e "      ${GREEN}✓${NC} Package removed"

# Remove session data if requested
echo -e "${YELLOW}[3/3]${NC} Cleaning up..."
if [[ "$REMOVE_DATA" =~ ^[Yy]$ ]]; then
    rm -rf "$HOME/.xterm"
    echo -e "      ${GREEN}✓${NC} Session data removed"
else
    echo -e "      ${BLUE}ℹ${NC} Session data preserved in ~/.xterm/"
    echo -e "        (Delete manually with: rm -rf ~/.xterm)"
fi

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✓ X Terminal has been uninstalled${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  To reinstall: ${YELLOW}./install.sh${NC}"
echo ""

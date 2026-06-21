#!/usr/bin/env bash
# CodeCTO Installation Script

set -e

echo "🚀 Welcome to CodeCTO - The Enterprise AI Reviewer & Scanner"
echo "--------------------------------------------------------"

# 1. Check prerequisites
if ! command -v git &> /dev/null; then
    echo "❌ Error: git is required but not installed."
    exit 1
fi

if ! command -v uv &> /dev/null; then
    echo "🔧 uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

# 2. Clone the repository
INSTALL_DIR="$HOME/.codecto"
if [ -d "$INSTALL_DIR" ]; then
    echo "⚠️ CodeCTO is already installed at $INSTALL_DIR."
    echo "🔄 Pulling latest updates..."
    cd "$INSTALL_DIR"
    git pull origin main || true
else
    echo "📦 Cloning CodeCTO repository..."
    # Replace with the actual URL when published
    # git clone https://github.com/codecto-ai/codecto.git "$INSTALL_DIR"
    echo "(Mock clone) Creating $INSTALL_DIR"
    mkdir -p "$INSTALL_DIR"
fi

cd "$INSTALL_DIR" || exit

# 3. Setup Virtual Environment
echo "🐍 Setting up Python environment with uv..."
uv venv
source .venv/bin/activate
uv pip install -e .

# 4. Alias configuration
SHELL_RC="$HOME/.bashrc"
if [[ "$SHELL" == *"zsh"* ]]; then
    SHELL_RC="$HOME/.zshrc"
elif [[ "$SHELL" == *"fish"* ]]; then
    SHELL_RC="$HOME/.config/fish/config.fish"
fi

echo "🔗 Creating CLI alias 'codecto'..."
if [[ "$SHELL" == *"fish"* ]]; then
    if ! grep -q "alias codecto=" "$SHELL_RC"; then
        echo "alias codecto=\"$INSTALL_DIR/.venv/bin/codecto\"" >> "$SHELL_RC"
    fi
else
    if ! grep -q "alias codecto=" "$SHELL_RC"; then
        echo "alias codecto=\"$INSTALL_DIR/.venv/bin/codecto\"" >> "$SHELL_RC"
    fi
fi

echo ""
echo "✅ CodeCTO has been successfully installed!"
echo "Please restart your terminal or run:"
echo "  source $SHELL_RC"
echo ""
echo "Get started by running:"
echo "  codecto init ."
echo "  codecto scan ."

#!/bin/bash

# Install Git Hooks for AutoApply AI Agent
# Sets up pre-commit hooks to prevent secret leakage

echo "🔧 Installing Git hooks..."

# Check if .git exists
if [ ! -d .git ]; then
    echo "❌ Error: Not a Git repository"
    echo "Run 'git init' first"
    exit 1
fi

# Create hooks directory if it doesn't exist
mkdir -p .git/hooks

# Copy pre-commit hook
if [ -f scripts/pre-commit-hook.sh ]; then
    cp scripts/pre-commit-hook.sh .git/hooks/pre-commit
    chmod +x .git/hooks/pre-commit
    echo "✅ Pre-commit hook installed"
else
    echo "❌ Error: scripts/pre-commit-hook.sh not found"
    exit 1
fi

echo ""
echo "🎉 Git hooks installed successfully!"
echo ""
echo "The pre-commit hook will now:"
echo "  • Block commits containing .env files"
echo "  • Block commits containing credentials.json"
echo "  • Scan for hardcoded API keys"
echo "  • Warn about database and log files"
echo ""
echo "To bypass hook (not recommended):"
echo "  git commit --no-verify"
echo ""

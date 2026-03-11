#!/bin/bash

# Git Pre-commit Hook for AutoApply AI Agent
# Prevents committing secrets and sensitive files

# ANSI color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "🔒 Running security checks before commit..."

# Check 1: Prevent .env files from being committed
if git diff --cached --name-only | grep -E "^\.env$|^\.env\.local$"; then
    echo -e "${RED}❌ COMMIT BLOCKED!${NC}"
    echo ""
    echo "You are trying to commit .env or .env.local file!"
    echo "This file contains secrets and should NEVER be committed."
    echo ""
    echo "To fix:"
    echo "  git reset HEAD .env"
    echo ""
    exit 1
fi

# Check 2: Prevent credentials.json from being committed
if git diff --cached --name-only | grep -q "credentials.json"; then
    echo -e "${RED}❌ COMMIT BLOCKED!${NC}"
    echo ""
    echo "You are trying to commit credentials.json!"
    echo "This contains Google API credentials and should NOT be committed."
    echo ""
    echo "To fix:"
    echo "  git reset HEAD credentials.json"
    echo ""
    exit 1
fi

# Check 3: Scan staged Python files for hardcoded API keys
for file in $(git diff --cached --name-only --diff-filter=ACM | grep '\.py$'); do
    # Look for API key patterns
    if grep -E "sk-[a-zA-Z0-9]{20,}|OPENAI_API_KEY\s*=\s*['\"]sk-" "$file" > /dev/null 2>&1; then
        echo -e "${RED}❌ COMMIT BLOCKED!${NC}"
        echo ""
        echo "File '$file' contains what appears to be a hardcoded API key!"
        echo ""
        echo "Secrets should ONLY be loaded from environment variables:"
        echo "  ✅ GOOD: os.getenv('OPENAI_API_KEY')"
        echo "  ❌ BAD:  OPENAI_API_KEY = 'sk-...'"
        echo ""
        exit 1
    fi
done

# Check 4: Warn about database files
if git diff --cached --name-only | grep -E "\\.db$|\\.sqlite"; then
    echo -e "${YELLOW}⚠️  WARNING: You are committing database files${NC}"
    echo "Database files may contain sensitive data and should usually be ignored."
    echo ""
    read -p "Are you sure you want to commit database files? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Commit cancelled."
        exit 1
    fi
fi

# Check 5: Warn about log files
if git diff --cached --name-only | grep -E "\\.log$"; then
    echo -e "${YELLOW}⚠️  WARNING: You are committing log files${NC}"
    echo "Log files may contain PII or sensitive data."
    echo ""
    read -p "Continue with commit? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Commit cancelled."
        exit 1
    fi
fi

echo "✅ Security checks passed"
exit 0

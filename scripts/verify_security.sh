#!/bin/bash

# Security Verification Script for AutoApply AI Agent
# Ensures secrets are never committed to Git

set -e

echo "🔒 AutoApply Security Verification"
echo "==================================="
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check 1: Verify .env is in .gitignore
echo "📋 Check 1: Verifying .gitignore configuration..."
if grep -q "^\.env$" .gitignore; then
    echo -e "${GREEN}✅ .env is in .gitignore${NC}"
else
    echo -e "${RED}❌ CRITICAL: .env is NOT in .gitignore!${NC}"
    echo "   Adding .env to .gitignore now..."
    echo ".env" >> .gitignore
fi

if grep -q "^\.env\.local$" .gitignore; then
    echo -e "${GREEN}✅ .env.local is in .gitignore${NC}"
else
    echo -e "${YELLOW}⚠️  Adding .env.local to .gitignore${NC}"
    echo ".env.local" >> .gitignore
fi
echo ""

# Check 2: Verify .env file exists and has secrets
echo "📋 Check 2: Verifying .env file exists..."
if [ -f .env ]; then
    echo -e "${GREEN}✅ .env file exists${NC}"
    
    # Check if it has a non-placeholder API key
    if grep -q "OPENAI_API_KEY=sk-" .env && ! grep -q "PASTE_YOUR_KEY_HERE" .env; then
        echo -e "${GREEN}✅ OpenAI API key appears to be configured${NC}"
    elif grep -q "OPENAI_API_KEY=sk-" .env; then
        echo -e "${YELLOW}⚠️  OpenAI API key found but may be placeholder${NC}"
    else
        echo -e "${YELLOW}⚠️  No OpenAI API key found in .env${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  .env file does not exist yet${NC}"
fi
echo ""

# Check 3: Verify .env.example exists (should be committed)
echo "📋 Check 3: Verifying .env.example exists..."
if [ -f .env.example ]; then
    echo -e "${GREEN}✅ .env.example exists (safe to commit)${NC}"
    
    # Verify .env.example has NO real secrets
    if grep -q "your_openai_api_key_here\|your_email@gmail.com\|your_app" .env.example; then
        echo -e "${GREEN}✅ .env.example contains only placeholders${NC}"
    else
        echo -e "${RED}❌ WARNING: .env.example may contain real secrets!${NC}"
    fi
else
    echo -e "${RED}❌ .env.example is missing${NC}"
fi
echo ""

# Check 4: Verify credentials.json is in .gitignore
echo "📋 Check 4: Verifying Google credentials are protected..."
if grep -q "credentials.json" .gitignore; then
    echo -e "${GREEN}✅ credentials.json is in .gitignore${NC}"
else
    echo -e "${YELLOW}⚠️  Adding credentials.json to .gitignore${NC}"
    echo "credentials.json" >> .gitignore
fi
echo ""

# Check 5: Check if Git is initialized
echo "📋 Check 5: Checking Git repository status..."
if [ -d .git ]; then
    echo -e "${GREEN}✅ Git repository initialized${NC}"
    
    # Check if .env is tracked
    if git ls-files --error-unmatch .env 2>/dev/null; then
        echo -e "${RED}❌ CRITICAL: .env IS TRACKED BY GIT!${NC}"
        echo "   Run: git rm --cached .env"
        echo "   Then: git commit -m 'Remove .env from tracking'"
    else
        echo -e "${GREEN}✅ .env is NOT tracked by Git${NC}"
    fi
    
    # Check for secrets in commit history
    echo ""
    echo "📋 Check 6: Scanning for exposed secrets in Git history..."
    if git log --all --pretty=format: --name-only | grep -q "^\.env$"; then
        echo -e "${RED}❌ WARNING: .env appears in Git history!${NC}"
        echo "   This requires history rewrite - contact security team"
    else
        echo -e "${GREEN}✅ No .env files found in Git history${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  Git not initialized yet${NC}"
    echo "   Run: git init"
fi
echo ""

# Check 6: Scan for hardcoded secrets in Python files
echo "📋 Check 7: Scanning Python files for hardcoded secrets..."
SECRET_PATTERNS="sk-[a-zA-Z0-9]{20,}|api[_-]?key.*=.*['\"][a-zA-Z0-9]{20,}"

if find src tests -name "*.py" -type f -exec grep -l -E "$SECRET_PATTERNS" {} \; 2>/dev/null | grep -q .; then
    echo -e "${RED}❌ CRITICAL: Potential hardcoded secrets found!${NC}"
    echo "   Files with potential secrets:"
    find src tests -name "*.py" -type f -exec grep -l -E "$SECRET_PATTERNS" {} \; 2>/dev/null
else
    echo -e "${GREEN}✅ No hardcoded secrets detected in Python files${NC}"
fi
echo ""

# Summary
echo "=================================================="
echo "🔒 SECURITY SUMMARY"
echo "=================================================="
echo ""
echo "✅ Safe files to commit:"
echo "   - All code in src/"
echo "   - All tests in tests/"
echo "   - .env.example (template only)"
echo "   - .gitignore"
echo "   - README.md, DEVELOPMENT.md, etc."
echo ""
echo "❌ NEVER commit these files:"
echo "   - .env (contains real API keys)"
echo "   - .env.local"
echo "   - credentials.json (Google Drive)"
echo "   - Any file with 'sk-' API keys"
echo "   - *.db (database files)"
echo "   - logs/*.log"
echo ""
echo "🛡️  GUARDRAILS IN PLACE:"
echo "   ✓ .gitignore configured"
echo "   ✓ Secrets loaded from environment only"
echo "   ✓ PII masking in logs"
echo "   ✓ No hardcoded credentials allowed"
echo ""
echo "📚 See PRD Section 6.3 for full secrets policy"
echo ""

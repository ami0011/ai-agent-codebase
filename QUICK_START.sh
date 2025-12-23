#!/bin/bash

# ============================================================================
# Payment Agent System - Quick Start Script
# ============================================================================
# This script automates the startup of both MCP Server and Agent Service.
# It handles dependency installation, Prisma client generation, and health checks.
#
# Usage:
#   ./QUICK_START.sh
#
# Prerequisites:
#   - Node.js 18+ installed
#   - Python 3.11+ installed
#   - PostgreSQL database running
#   - Environment files configured (.env in mcp-server and agent-service)
#
# What this script does:
#   1. Checks if ports 3000 and 8000 are available
#   2. Installs MCP server dependencies if needed
#   3. Generates Prisma client if needed
#   4. Starts MCP Server in background
#   5. Waits for MCP Server to be ready
#   6. Installs Agent Service dependencies if needed
#   7. Starts Agent Service in background
#   8. Waits for Agent Service to be ready
#   9. Displays success message with next steps
# ============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║     Payment Agent System - Quick Start                      ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}This script will:${NC}"
echo -e "  • Check prerequisites and ports"
echo -e "  • Install dependencies if needed"
echo -e "  • Start MCP Server (port 3000)"
echo -e "  • Start Agent Service (port 8000)"
echo -e "  • Verify both services are healthy"
echo ""

# Create logs directory
mkdir -p logs

# Function to check if port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        return 0
    else
        return 1
    fi
}

# Check if ports are already in use
if check_port 3000; then
    echo -e "${YELLOW}⚠️  Port 3000 is already in use (MCP Server may be running)${NC}"
    echo -e "${YELLOW}   You may need to stop the existing process first${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

if check_port 8000; then
    echo -e "${YELLOW}⚠️  Port 8000 is already in use (Agent Service may be running)${NC}"
    echo -e "${YELLOW}   You may need to stop the existing process first${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check for environment files
echo -e "${BLUE}Checking environment files...${NC}"
if [ ! -f "mcp-server/.env" ]; then
    echo -e "${YELLOW}⚠️  mcp-server/.env not found${NC}"
    echo -e "${YELLOW}   Please copy mcp-server/.env.example to mcp-server/.env and configure it${NC}"
    exit 1
fi

if [ ! -f "agent-service/.env" ]; then
    echo -e "${YELLOW}⚠️  agent-service/.env not found${NC}"
    echo -e "${YELLOW}   Please copy agent-service/.env.example to agent-service/.env and configure it${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Environment files found${NC}"
echo ""

# ============================================================================
# Step 1: Start MCP Server
# ============================================================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}Step 1: Starting MCP Server...${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
cd mcp-server

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}Installing MCP server dependencies...${NC}"
    npm install
    echo -e "${GREEN}✅ Dependencies installed${NC}"
else
    echo -e "${GREEN}✅ Dependencies already installed${NC}"
fi

# Generate Prisma client if needed
if [ ! -d "node_modules/.prisma" ]; then
    echo -e "${YELLOW}Generating Prisma client...${NC}"
    npm run prisma:generate
    echo -e "${GREEN}✅ Prisma client generated${NC}"
else
    echo -e "${GREEN}✅ Prisma client already generated${NC}"
fi

# Start MCP server in background
npm run dev > ../logs/mcp-server.log 2>&1 &
MCP_PID=$!
echo -e "${GREEN}✅ MCP Server started (PID: $MCP_PID)${NC}"
echo "   Logs: logs/mcp-server.log"

# Wait for MCP server to be ready
echo "Waiting for MCP server to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:3000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ MCP Server is ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}❌ MCP Server failed to start${NC}"
        exit 1
    fi
    sleep 1
done

# ============================================================================
# Step 2: Start Agent Service
# ============================================================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}Step 2: Starting Agent Service...${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
cd ../agent-service

# Check if dependencies are installed
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo -e "${YELLOW}Installing agent service dependencies...${NC}"
    pip3 install -r requirements.txt
    echo -e "${GREEN}✅ Dependencies installed${NC}"
else
    echo -e "${GREEN}✅ Dependencies already installed${NC}"
fi

# Start agent service in background
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload > ../logs/agent-service.log 2>&1 &
AGENT_PID=$!
echo -e "${GREEN}✅ Agent Service started (PID: $AGENT_PID)${NC}"
echo "   Logs: logs/agent-service.log"

# Wait for agent service to be ready
echo "Waiting for agent service to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Agent Service is ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}❌ Agent Service failed to start${NC}"
        exit 1
    fi
    sleep 1
done

# ============================================================================
# Success Summary
# ============================================================================
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║              All Services Started Successfully!              ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${BLUE}Service URLs:${NC}"
echo -e "  MCP Server:     ${GREEN}http://localhost:3000${NC}"
echo -e "  Agent Service:  ${GREEN}http://localhost:8000${NC}"
echo ""

echo -e "${BLUE}Quick Health Checks:${NC}"
echo -e "  ${YELLOW}curl http://localhost:3000/health${NC}"
echo -e "  ${YELLOW}curl http://localhost:8000/health${NC}"
echo ""

echo -e "${BLUE}Process IDs (saved for easy cleanup):${NC}"
echo -e "  MCP Server PID: ${GREEN}$MCP_PID${NC}"
echo -e "  Agent Service PID: ${GREEN}$AGENT_PID${NC}"
echo ""

echo -e "${BLUE}Next Steps:${NC}"
echo -e "  1. Test the system: ${YELLOW}cd cli-client && python3 client.py${NC}"
echo -e "  2. View logs: ${YELLOW}tail -f logs/mcp-server.log${NC}"
echo -e "  3. View logs: ${YELLOW}tail -f logs/agent-service.log${NC}"
echo -e "  4. Read documentation: ${YELLOW}cat README.md${NC}"
echo -e "  5. See testing guide: ${YELLOW}cat TESTING_GUIDE.md${NC}"
echo ""

echo -e "${BLUE}To Stop Services:${NC}"
echo -e "  ${YELLOW}kill $MCP_PID $AGENT_PID${NC}"
echo -e "  ${YELLOW}Or use: lsof -ti:3000 | xargs kill -9 && lsof -ti:8000 | xargs kill -9${NC}"
echo ""

# Save PIDs to file for easy cleanup
echo "$MCP_PID" > /tmp/payment-agent-mcp.pid
echo "$AGENT_PID" > /tmp/payment-agent-service.pid

echo -e "${GREEN}✅ PIDs saved to /tmp/payment-agent-*.pid${NC}"
echo -e "${GREEN}✅ Services are running in the background${NC}"
echo ""


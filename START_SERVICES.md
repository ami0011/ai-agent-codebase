# Starting Services - Step by Step Guide

This guide provides detailed instructions to start all services manually. Follow each step carefully to ensure everything runs correctly.

## Quick Start (Automated)

If you prefer automated startup, use the quick start script:

```bash
./QUICK_START.sh
```

This script will automatically:
- Check prerequisites
- Install dependencies if needed
- Start MCP Server
- Start Agent Service
- Verify both services are healthy

For manual setup, continue reading below.

## Prerequisites Check

Before starting, make sure you have:

- ✅ **Node.js 18+** installed (`node --version`)
- ✅ **Python 3.11+** installed (`python3 --version`)
- ✅ **PostgreSQL** database running and accessible
- ✅ **Database created** with tables and seed data (see [DATABASE_SETUP.md](DATABASE_SETUP.md))
- ✅ **Groq API Key** (get from https://console.groq.com/) OR Azure OpenAI credentials
- ✅ **Environment files** configured (copy from `.env.example` files)

### Database Setup (Required First!)

**⚠️ IMPORTANT:** You must set up the database before starting services.

See [DATABASE_SETUP.md](DATABASE_SETUP.md) for complete instructions. Quick steps:

```bash
# 1. Create database
psql -U postgres -c "CREATE DATABASE payment_db;"

# 2. Configure mcp-server/.env
DATABASE_URL="postgresql://postgres@localhost:5432/payment_db?schema=public"

# 3. Run migrations
cd mcp-server
npm run prisma:generate
npm run prisma:migrate

# 4. Seed sample data
psql -U postgres -d payment_db -f seed.sql
```

### Setting Up Environment Files

**1. MCP Server Environment:**
```bash
cd mcp-server
cp .env.example .env
# Edit .env and set DATABASE_URL
```

**2. Agent Service Environment:**
```bash
cd agent-service
cp .env.example .env
# Edit .env and set:
# - LLM_PROVIDER="groq"
# - GROQ_API_KEY="your-api-key"
# - MCP_SERVER_URL="http://localhost:3000"
```

See [LLM_PROVIDER_SETUP.md](LLM_PROVIDER_SETUP.md) for detailed LLM configuration.

## Step 1: Prepare MCP Server

**Open Terminal 1**

```bash
# Navigate to MCP server directory
cd mcp-server

# Check if dependencies are installed
ls node_modules 2>/dev/null || echo "Dependencies not installed"

# If dependencies are missing, install them
npm install
# OR if using yarn:
yarn install

# Check if Prisma client is generated
ls node_modules/.prisma 2>/dev/null || echo "Prisma client not generated"

# If Prisma client is missing, generate it
npm run prisma:generate
# OR: yarn prisma:generate

# Verify environment file exists
ls .env || echo "⚠️  .env file missing - copy from .env.example"
```

## Step 2: Start MCP Server

**Still in Terminal 1**

```bash
# Make sure port 3000 is free
lsof -ti:3000 | xargs kill -9 2>/dev/null || echo "Port 3000 is free"

# Start the server
npm run dev
# OR: yarn dev

# You should see:
# info: mcp_server_started MCP Server running on port 3000
# info: mcp_server_prisma_connected Prisma client connected successfully
```

**✅ MCP Server is running when you see:**
- Server started message
- Prisma connected message
- No error messages

**Keep Terminal 1 open** - the server will keep running here.

## Step 3: Verify MCP Server

**Open a new terminal (Terminal 2) to test:**

```bash
# Test health endpoint
curl http://localhost:3000/health

# Expected response:
# {"status":"healthy","service":"mcp-server","timestamp":"..."}
```

If you see the health response, MCP Server is working! ✅

## Step 4: Prepare Agent Service

**In Terminal 2 (or open Terminal 3)**

```bash
# Navigate to agent service directory
cd agent-service

# Check if dependencies are installed
python3 -c "import fastapi" 2>/dev/null && echo "✅ Dependencies installed" || echo "❌ Dependencies missing"

# If dependencies are missing, install them
pip3 install -r requirements.txt

# Verify environment file exists
ls .env || echo "⚠️  .env file missing - copy from .env.example"
```

## Step 5: Start Agent Service

**Still in Terminal 2**

```bash
# Make sure port 8000 is free
lsof -ti:8000 | xargs kill -9 2>/dev/null || echo "Port 8000 is free"

# Start the server
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

# You should see:
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Application startup complete
```

**✅ Agent Service is running when you see:**
- Uvicorn running message
- Application startup complete
- No error messages

**Keep Terminal 2 open** - the server will keep running here.

## Step 6: Verify Agent Service

**Open a new terminal (Terminal 3) to test:**

```bash
# Test health endpoint
curl http://localhost:8000/health

# Expected response:
# {
#   "status": "healthy",
#   "service": "payment-agent-system",
#   "checks": {
#     "mcp_server": "connected",
#     "llm": "available"
#   }
# }
```

If you see the health response with both checks passing, Agent Service is working! ✅

## Step 7: Start CLI Client (Optional)

**In Terminal 3**

```bash
# Navigate to CLI client directory
cd cli-client

# Check if dependencies are installed
python3 -c "import requests, sseclient, colorama" 2>/dev/null && echo "✅ Dependencies installed" || echo "❌ Dependencies missing"

# If dependencies are missing, install them
pip3 install -r requirements.txt

# Start the CLI client
python3 client.py
```

## Summary

You should now have:

- ✅ **Terminal 1**: MCP Server running on port 3000
- ✅ **Terminal 2**: Agent Service running on port 8000
- ✅ **Terminal 3**: CLI Client (optional, for testing)

## Quick Verification

Run these commands to verify everything is working:

```bash
# Check MCP Server
curl http://localhost:3000/health

# Check Agent Service
curl http://localhost:8000/health

# Both should return healthy status
```

## Stopping Services

To stop services:

1. **MCP Server**: Press `Ctrl+C` in Terminal 1
2. **Agent Service**: Press `Ctrl+C` in Terminal 2
3. **CLI Client**: Type `/quit` or press `Ctrl+C` in Terminal 3

Or kill by port:

```bash
# Kill MCP Server
lsof -ti:3000 | xargs kill -9

# Kill Agent Service
lsof -ti:8000 | xargs kill -9
```

## Troubleshooting

### Port Already in Use

If you get "port already in use" error:

```bash
# Find what's using the port
lsof -i :3000  # For MCP Server
lsof -i :8000  # For Agent Service

# Kill the process
lsof -ti:3000 | xargs kill -9
lsof -ti:8000 | xargs kill -9
```

### MCP Server Won't Start

- Check `.env` file exists and has `DATABASE_URL`
- Verify PostgreSQL is running
- Check database connection: `psql $DATABASE_URL`
- Run `npm run prisma:generate` if Prisma client is missing

### Agent Service Won't Start

- Check `.env` file exists and has LLM credentials (Groq or Azure OpenAI)
- Verify `LLM_PROVIDER` is set correctly ("groq" or "azure_openai")
- Verify MCP Server is running: `curl http://localhost:3000/health`
- Check Python dependencies: `pip3 install -r requirements.txt`
- Check logs: `tail -f agent-service/logs/agent-service.log`

### Services Can't Connect

- Verify both services are running
- Check `.env` files have correct URLs
- Test connectivity: `curl http://localhost:3000/health` from agent service machine

## Next Steps

Once services are running:

1. **Test with CLI Client**: See `TESTING_GUIDE.md`
2. **Check Logs**: 
   - MCP Server: `tail -f mcp-server/logs/mcp-server.log`
   - Agent Service: `tail -f agent-service/logs/agent-service.log`
3. **Try Example Prompts**: See `TESTING_GUIDE.md` for test scenarios

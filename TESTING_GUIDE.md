# Testing Guide

This guide helps you test the Payment Agent System to ensure everything is working correctly.

## Prerequisites

Before testing, make sure:

- ✅ MCP Server is running (`curl http://localhost:3000/health`)
- ✅ Agent Service is running (`curl http://localhost:8000/health`)
- ✅ Database has some transaction data (optional, for transaction queries)

## Quick Health Checks

### 1. Test MCP Server

```bash
curl http://localhost:3000/health
```

**Expected:** `{"status":"healthy","service":"mcp-server","timestamp":"..."}`

### 2. Test Agent Service

```bash
curl http://localhost:8000/health
```

**Expected:**
```json
{
  "status": "healthy",
  "service": "payment-agent-system",
  "checks": {
    "mcp_server": "connected",
    "llm": "available"
  }
}
```

### 3. Run Automated System Test

```bash
cd agent-service
python3 ../test_system.py
```

This will test:
- MCP Server connection
- LLM connection
- Agent routing
- Error handler tool
- Transaction queries
- Full agent flow

## Testing with CLI Client

### Start CLI Client

```bash
cd cli-client
python3 client.py
```

You should see:
```
╔══════════════════════════════════════════════════════════════╗
║          Payment Agent System - CLI Client                   ║
║                                                              ║
║  Commands:                                                   ║
║    /new     - Start new session                             ║
║    /quit    - Exit application                              ║
╚══════════════════════════════════════════════════════════════╝

Session ID: [your-session-id]

You: 
```

## Test Scenarios

### Scenario 1: General Conversation

**Purpose:** Test router and conversation agent

**Input:**
```
Hello! What can you help me with?
```

**Expected Behavior:**
1. Router identifies this as a general conversation
2. Routes to Conversation Agent
3. Returns friendly greeting and explanation of capabilities

**What to Check:**
- ✅ Router decision appears (yellow text)
- ✅ Conversation agent responds (green text)
- ✅ Response is helpful and friendly
- ✅ No errors in logs

### Scenario 2: Transaction Query (Complete Parameters)

**Purpose:** Test payment agent with all required parameters

**Input:**
```
Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234
```

**Expected Behavior:**
1. Router identifies this as a payment query
2. Routes to Payment Agent
3. Payment Agent extracts all parameters
4. Calls `get_transaction_details` tool
5. Returns transaction details or "no results" message

**What to Check:**
- ✅ Router routes to payment agent
- ✅ Tool call appears (magenta text)
- ✅ Transaction details returned (if found in database)
- ✅ Or error handler provides user-friendly message (if not found)

### Scenario 3: Transaction Query (Missing Parameters)

**Purpose:** Test parameter collection

**Input:**
```
Check transaction from 2025-01-20
```

**Expected Behavior:**
1. Router routes to Payment Agent
2. Payment Agent identifies missing parameters
3. Asks user for: time, amount, and account last 4 digits

**What to Check:**
- ✅ Payment agent asks for missing parameters
- ✅ Clear, specific questions
- ✅ Doesn't attempt to query database with incomplete info

### Scenario 4: Transaction Query (No Results)

**Purpose:** Test error handling

**Input:**
```
Check transaction from 2025-12-31 at 23:59, amount 999.99, account ending 9999
```

**Expected Behavior:**
1. Router routes to Payment Agent
2. Payment Agent calls transaction tool
3. Tool returns empty results
4. Error handler tool is called
5. User-friendly "no results" message displayed

**What to Check:**
- ✅ Error handler tool is invoked
- ✅ Message is user-friendly (not technical error)
- ✅ Suggests checking parameters or date range

### Scenario 5: Follow-up Conversation

**Purpose:** Test session continuity

**Input Sequence:**
```
User: Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234
Agent: [Returns transaction details]
User: What was the recipient name?
```

**Expected Behavior:**
1. Payment Agent references previous transaction
2. Provides recipient information from context

**What to Check:**
- ✅ Agent remembers previous conversation
- ✅ Can answer follow-up questions
- ✅ Session ID is maintained

## Testing with cURL

### Test Conversation Agent

```bash
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "test-session-123",
    "message": "Hello, what can you help me with?"
  }'
```

**Expected:** SSE stream with router and conversation agent responses

### Test Payment Agent

```bash
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "test-session-123",
    "message": "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
  }'
```

**Expected:** SSE stream with router, payment agent, and tool call events

## Validation Checklist

Use this checklist to verify the system is working correctly:

### Infrastructure
- [ ] MCP Server starts without errors
- [ ] Agent Service starts without errors
- [ ] Both services respond to health checks
- [ ] Database connection works
- [ ] Prisma client is generated

### Router Agent
- [ ] Correctly identifies conversation queries
- [ ] Correctly identifies payment queries
- [ ] Routes to appropriate agent
- [ ] Logs routing decisions

### Conversation Agent
- [ ] Responds to greetings appropriately
- [ ] Provides helpful information
- [ ] Doesn't attempt to query transactions
- [ ] Logs responses

### Payment Agent
- [ ] Extracts date parameter correctly
- [ ] Extracts time parameter correctly
- [ ] Extracts amount parameter correctly
- [ ] Extracts account last 4 digits correctly
- [ ] Asks for missing parameters
- [ ] Calls transaction tool when all params present
- [ ] Formats results nicely

### Tools
- [ ] `get_transaction_details` queries database
- [ ] `handle_transaction_error` provides user-friendly messages
- [ ] Tools handle errors gracefully
- [ ] Tool calls are logged

### Error Handling
- [ ] No results scenario handled gracefully
- [ ] Invalid parameters handled gracefully
- [ ] Network errors handled gracefully
- [ ] Database errors handled gracefully

### Logging
- [ ] MCP Server logs are created
- [ ] Agent Service logs are created
- [ ] Logs contain structured JSON
- [ ] Logs are readable and useful

### SSE Streaming
- [ ] Events stream correctly
- [ ] Router events appear
- [ ] Agent response events appear
- [ ] Tool call events appear
- [ ] Done event signals completion

## Debugging

### Check Logs

**MCP Server Logs:**
```bash
tail -f mcp-server/logs/mcp-server.log
```

Look for:
- `tool_invoked` - Tool calls
- `tool_completed` - Tool results
- `db_query_executed` - Database queries
- `error` - Any errors

**Agent Service Logs:**
```bash
tail -f agent-service/logs/agent-service.log
```

Look for:
- `router_decision` - Routing decisions
- `agent_response_generated` - Agent responses
- `tool_call` - Tool invocations
- `error` - Any errors

### Common Issues and Solutions

#### Issue: MCP Server Not Connecting

**Symptoms:**
- Health check fails
- Agent service shows "mcp_server": "disconnected"

**Solutions:**
1. Check `DATABASE_URL` in `mcp-server/.env`
2. Verify PostgreSQL is running
3. Test connection: `psql $DATABASE_URL`
4. Check Prisma client: `npm run prisma:generate`
5. Review logs: `tail -f mcp-server/logs/mcp-server.log`

#### Issue: LLM Not Working

**Symptoms:**
- Agent service shows "llm": "unavailable"
- No agent responses
- Timeout errors

**Solutions:**
1. Verify Azure OpenAI credentials in `agent-service/.env`
2. Check API endpoint format (should end with `/`)
3. Verify deployment name matches
4. Check API version compatibility
5. Review LangSmith traces (if enabled)

#### Issue: Router Not Working Correctly

**Symptoms:**
- Wrong agent selected
- All queries go to same agent
- Routing errors

**Solutions:**
1. Check router prompt: `agent-service/src/prompts/router_prompt.txt`
2. Verify LLM is responding correctly
3. Review router logs for decisions
4. Test LLM directly with router prompt

#### Issue: Transaction Queries Failing

**Symptoms:**
- Tool calls fail
- No results even when data exists
- Timeout errors

**Solutions:**
1. Verify MCP server is accessible: `curl http://localhost:3000/health`
2. Check database has transaction data
3. Verify query parameters format
4. Check MCP client logs
5. Test MCP endpoint directly: `curl -X POST http://localhost:3000/tools/query_transactions ...`

#### Issue: Error Handler Not Working

**Symptoms:**
- Technical errors shown to user
- No user-friendly messages
- Error handler tool not called

**Solutions:**
1. Verify error handler tool is in `PAYMENT_AGENT_TOOLS`
2. Check agent has access to tools
3. Review tool call logs
4. Test error handler tool directly

## Performance Testing

### Response Time

Measure time from request to first response:

```bash
time curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}' > /dev/null
```

**Expected:** < 3 seconds for first response

### Concurrent Requests

Test with multiple simultaneous requests:

```bash
# Run 5 concurrent requests
for i in {1..5}; do
  curl -X POST http://localhost:8000/chat/stream \
    -H "Content-Type: application/json" \
    -d "{\"message\": \"Test $i\"}" &
done
wait
```

**Expected:** All requests complete successfully

## Next Steps

After testing:

1. Review logs for any warnings or errors
2. Check LangSmith traces (if enabled) for LLM performance
3. Verify database queries are efficient
4. Test edge cases and error scenarios
5. Document any issues found

For more information, see:
- `README.md` - Full project documentation
- `START_SERVICES.md` - How to start services
- `QUICK_START.sh` - Automated startup script

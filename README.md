# Payment Agent System

A production-ready proof-of-concept (POC) for an intelligent payment information system that uses AI agents to help users query transaction data through natural language conversations. Built with LangGraph for agent orchestration, FastAPI for the API layer, and a microservices architecture.

## 📋 Table of Contents

- [Overview](#overview)
- [What Problem Does This Solve?](#what-problem-does-this-solve)
- [System Architecture](#system-architecture)
- [Key Components](#key-components)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)

## 🎯 Overview

The Payment Agent System is an AI-powered backend service that allows users to query transaction information using natural language. Instead of writing complex SQL queries or using a rigid API, users can simply ask questions like:

- "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
- "What transactions did I make yesterday?"
- "Show me payments over $500"

The system uses multiple specialized AI agents that work together to understand user intent, extract relevant information, query the database, and provide user-friendly responses.

## 🤔 What Problem Does This Solve?

### Traditional Approach Problems:
- Users need to know SQL or complex API endpoints
- Rigid query structures require exact parameters
- Error messages are technical and unhelpful
- No conversational context or follow-up questions
- Requires technical knowledge to use

### Our Solution:
- ✅ Natural language interface - users ask questions in plain English
- ✅ Intelligent parameter extraction - system understands partial information
- ✅ Conversational context - remembers previous queries in the session
- ✅ User-friendly error handling - helpful messages when queries fail
- ✅ Multi-agent architecture - specialized agents for different tasks
- ✅ Real-time streaming - responses appear as they're generated

## 🏗️ System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│              (CLI Client, Postman, Web App, etc.)                │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP/SSE Streaming
┌──────────────────────────▼──────────────────────────────────────┐
│                    Agent Service (FastAPI)                      │
│                      Port: 8000                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  POST /chat/stream                                       │    │
│  │  - Receives: sessionId, message                          │    │
│  │  - Returns: SSE stream with agent responses              │    │
│  └────────────────────────────────────────────────────────┘    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ LangGraph Orchestration
┌──────────────────────────▼──────────────────────────────────────┐
│                    LangGraph Agent System                       │
│                                                                  │
│  ┌──────────────────────────────────────────────────────┐      │
│  │           Router Agent (Entry Point)                 │      │
│  │  • Analyzes user message                              │      │
│  │  • Determines intent (conversation vs payment query)  │      │
│  │  • Routes to appropriate specialized agent            │      │
│  └───────────────┬────────────────┬─────────────────────┘      │
│                  │                │                              │
│     ┌────────────▼─────┐    ┌────▼──────────────┐             │
│     │ Conversation      │    │  Payment Agent     │             │
│     │ Agent             │    │                    │             │
│     │ • General chat    │    │ • Extracts params  │             │
│     │ • Greetings       │    │ • Validates data   │             │
│     │ • Information     │    │ • Calls tools      │             │
│     └───────────────────┘    │ • Formats results │             │
│                               └────────┬───────────┘             │
│                                        │ Tool Calls              │
│                               ┌────────▼───────────┐             │
│                               │  LangChain Tools   │             │
│                               │  • get_transaction │             │
│                               │  • error_handler   │             │
│                               └────────┬───────────┘             │
└────────────────────────────────────────┼─────────────────────────┘
                                         │ HTTP REST API
┌────────────────────────────────────────▼─────────────────────────┐
│                    MCP Server (Express/Node.js)                  │
│                         Port: 3000                                │
│  ┌──────────────────────────────────────────────────────┐       │
│  │  REST API Endpoints:                                  │       │
│  │  • POST /tools/query_transactions                     │       │
│  │  • GET  /tools/chat_history/:sessionId                │       │
│  │  • POST /tools/save_chat_message                     │       │
│  │  • GET  /health                                       │       │
│  └──────┬───────────────────────────────────────────────┘       │
└─────────┼───────────────────────────────────────────────────────┘
          │ Prisma ORM
┌─────────▼───────────────────────────────────────────────────────┐
│                    PostgreSQL Database                            │
│                                                                   │
│  Tables:                                                         │
│  • Transaction - Payment transaction records                    │
│  • ChatHistory - Conversation history per session                │
└───────────────────────────────────────────────────────────────────┘
```

### Communication Flow

1. **User sends message** → CLI Client or API client
2. **FastAPI receives request** → Validates and starts SSE stream
3. **Router Agent analyzes** → Determines if it's a conversation or payment query
4. **Specialized Agent handles** → Conversation Agent or Payment Agent processes request
5. **Payment Agent extracts parameters** → Date, time, amount, account number
6. **Tool is called** → `get_transaction_details` tool queries MCP server
7. **MCP Server queries database** → Uses Prisma ORM to query PostgreSQL
8. **Results returned** → Formatted and streamed back to user via SSE
9. **History saved** → Conversation saved to database for context

## 🔧 Key Components

### 1. Router Agent
**Purpose:** Entry point that analyzes user intent and routes to the right agent

**Responsibilities:**
- Analyzes user message using LLM
- Determines if query is:
  - General conversation (greetings, questions, chit-chat)
  - Payment/transaction query (needs database lookup)
- Routes to appropriate specialized agent

**Example:**
- Input: "Hello, how are you?" → Routes to Conversation Agent
- Input: "Check transaction from..." → Routes to Payment Agent

### 2. Conversation Agent
**Purpose:** Handles general chat, greetings, and informational queries

**Responsibilities:**
- Responds to greetings and casual conversation
- Explains system capabilities
- Provides helpful information
- Does NOT query the database

**Example:**
- User: "What can you help me with?"
- Agent: "I can help you check transaction details. Just provide me with the date, time, amount, and last 4 digits of the account..."

### 3. Payment Agent
**Purpose:** Handles transaction queries and database lookups

**Responsibilities:**
- Extracts transaction parameters from natural language:
  - Date (e.g., "2025-01-20")
  - Time (e.g., "14:30")
  - Amount (e.g., "100.50")
  - Account last 4 digits (e.g., "1234")
- Validates extracted parameters
- Calls `get_transaction_details` tool when all parameters are present
- Formats results in user-friendly way
- Handles errors gracefully using `handle_transaction_error` tool

**Example:**
- User: "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
- Agent extracts: date=2025-01-20, time=14:30, amount=100.50, account=1234
- Calls tool → Gets results → Formats response

### 4. MCP Server (Model Context Protocol Server)
**Purpose:** Database access layer that provides a REST API for database operations

**Responsibilities:**
- Provides REST endpoints for database queries
- Uses Prisma ORM for type-safe database access
- Handles database connection pooling
- Provides structured logging
- Validates requests before database queries

**Why Separate Service?**
- Separation of concerns (database logic separate from agent logic)
- Can be reused by other services
- Easier to scale independently
- Better security (database credentials isolated)

### 5. Tools (LangChain Tools)
**Purpose:** Bridge between agents and external systems (MCP Server)

**Available Tools:**
1. **`get_transaction_details`**
   - Queries MCP server for transactions
   - Validates parameters
   - Formats results

2. **`handle_transaction_error`**
   - Provides user-friendly error messages
   - Handles: no results, multiple results, invalid parameters
   - Suggests solutions to users

## 🚀 How It Works

### Example Flow: Transaction Query

1. **User Input:**
   ```
   "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
   ```

2. **Router Agent:**
   - Analyzes: "This is a payment/transaction query"
   - Routes to: Payment Agent

3. **Payment Agent:**
   - Extracts parameters:
     - Date: 2025-01-20
     - Time: 14:30
     - Amount: 100.50
     - Account: 1234
   - Validates all parameters are present
   - Calls `get_transaction_details` tool

4. **Tool Execution:**
   - Makes HTTP request to MCP Server: `POST /tools/query_transactions`
   - MCP Server queries PostgreSQL using Prisma
   - Returns transaction data

5. **Response Formatting:**
   - Payment Agent formats results:
     ```
     Transaction Details:
     - Date: 2025-01-20
     - Time: 14:30
     - Amount: $100.50
     - Sender: John Doe (Account: ****1234)
     - Recipient: Jane Smith
     - Status: SUCCESS
     - Transaction ID: TXN-12345
     ```

6. **History Saved:**
   - Conversation saved to database for future context

### Example Flow: Missing Parameters

1. **User Input:**
   ```
   "Check transaction from 2025-01-20"
   ```

2. **Router Agent:** Routes to Payment Agent

3. **Payment Agent:**
   - Extracts: Date = 2025-01-20
   - Missing: Time, Amount, Account
   - Asks user: "I need a few more details. Please provide the time, amount, and last 4 digits of the account."

4. **User provides missing info:**
   ```
   "At 14:30, amount 100.50, account ending 1234"
   ```

5. **Payment Agent:** Now has all parameters → Queries database

## 💻 Technology Stack

### Backend Services
- **FastAPI** (Python) - Modern, fast web framework for building APIs
- **LangGraph** - Agent orchestration and workflow management
- **LangChain** - Framework for building LLM applications
- **Groq** - LLM provider (Llama 3.1, Mixtral, Gemma) - Fast inference
- **Azure OpenAI** - Alternative LLM provider (GPT-4) - Supported but not default
- **Express.js** (Node.js) - Web framework for MCP server
- **TypeScript** - Type-safe JavaScript for MCP server

### Database & ORM
- **PostgreSQL** - Relational database
- **Prisma** - Type-safe ORM for Node.js/TypeScript

### Monitoring & Logging
- **LangSmith** - LLM monitoring and tracing (optional)
- **Structlog** (Python) - Structured logging
- **Winston** (Node.js) - Logging library

### Development Tools
- **SSE (Server-Sent Events)** - Real-time streaming
- **Pydantic** - Data validation
- **HTTPX** - Async HTTP client
- **Colorama** - Terminal colors for CLI

## 🏁 Getting Started

### Prerequisites

- **Node.js 18+** - For MCP server
- **Python 3.11+** - For Agent Service
- **PostgreSQL** - Database (can use Docker)
- **Database Setup** - Database must be created and seeded before starting (see [DATABASE_SETUP.md](DATABASE_SETUP.md))
- **Groq API Key** - For LLM access (get from https://console.groq.com/)
  - OR **Azure OpenAI Account** - Alternative LLM provider
- **LangSmith Account** (optional) - For monitoring

### Quick Start (Automated)

```bash
# 1. Clone repository
git clone <repository-url>
cd poc-payment-be-fast-api

# 2. Set up database (REQUIRED FIRST!)
# See DATABASE_SETUP.md for detailed instructions
psql -U postgres -c "CREATE DATABASE payment_db;"
cd mcp-server
cp .env.example .env
# Edit .env: DATABASE_URL="postgresql://postgres@localhost:5432/payment_db?schema=public"
npm install
npm run prisma:generate
npm run prisma:migrate
psql -U postgres -d payment_db -f seed.sql

# 3. Set up environment files
cp agent-service/.env.example agent-service/.env
# Edit agent-service/.env: Add Groq API key

# 4. Start all services automatically
./QUICK_START.sh
```

### Manual Setup

1. **Set up database first**: See [DATABASE_SETUP.md](DATABASE_SETUP.md) for complete database setup instructions
2. **Start services**: See [START_SERVICES.md](START_SERVICES.md) for detailed step-by-step instructions

### Environment Configuration

Each service needs a `.env` file. Copy from `.env.example`:

**MCP Server** (`mcp-server/.env`):
```env
DATABASE_URL="postgresql://user:password@localhost:5432/payment_db"
PORT=3000
NODE_ENV=development
```

**Agent Service** (`agent-service/.env`):
```env
# Choose LLM provider: "groq" or "azure_openai"
LLM_PROVIDER="groq"

# Groq Configuration (if using Groq)
# Get API key from https://console.groq.com/
GROQ_API_KEY="your-groq-api-key"
GROQ_API_URL="https://api.groq.com/openai/v1"
GROQ_MODEL_NAME="llama-3.1-8b-instant"

# Azure OpenAI Configuration (if using Azure)
# AZURE_OPENAI_API_KEY="your-key"
# AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
# AZURE_OPENAI_DEPLOYMENT_NAME="gpt-4"

# MCP Server URL
MCP_SERVER_URL="http://localhost:3000"

# LangSmith (Optional - for monitoring)
# LANGCHAIN_API_KEY="your-key"
# LANGCHAIN_PROJECT="payment-agent-system"
```

**CLI Client** (`cli-client/.env` - optional):
```env
API_BASE_URL="http://localhost:8000"
```

## 📁 Project Structure

```
poc-payment-be-fast-api/
├── mcp-server/                    # MCP Server (Node.js/TypeScript)
│   ├── src/
│   │   ├── index.ts              # Express server entry point
│   │   ├── tools/                # Tool implementations
│   │   │   ├── transactions.ts   # Transaction query logic
│   │   │   └── chat-history.ts   # Chat history management
│   │   ├── db/
│   │   │   └── prisma.ts         # Prisma client singleton
│   │   ├── config/
│   │   │   └── index.ts          # Configuration
│   │   └── utils/
│   │       └── logger.ts         # Winston logger
│   ├── prisma/
│   │   └── schema.prisma         # Database schema
│   ├── package.json
│   ├── .env.example
│   └── Dockerfile
│
├── agent-service/                 # Agent Service (Python/FastAPI)
│   ├── src/
│   │   ├── main.py               # FastAPI entry point
│   │   ├── api/
│   │   │   └── routes.py         # API endpoints
│   │   ├── agents/               # Agent implementations
│   │   │   ├── router.py         # Router agent
│   │   │   ├── conversation.py   # Conversation agent
│   │   │   ├── payment.py        # Payment agent
│   │   │   └── graph.py          # LangGraph workflow
│   │   ├── tools/                # LangChain tools
│   │   │   ├── transaction_tool.py
│   │   │   └── error_handler_tool.py
│   │   ├── prompts/              # System prompts
│   │   │   ├── router_prompt.txt
│   │   │   ├── conversation_prompt.txt
│   │   │   └── payment_prompt.txt
│   │   ├── models/               # Data models
│   │   │   ├── schemas.py        # Pydantic schemas
│   │   │   └── state.py          # LangGraph state
│   │   ├── config/               # Configuration
│   │   │   ├── settings.py       # Environment settings
│   │   │   └── llm.py            # LLM configuration
│   │   ├── mcp_client/           # MCP server HTTP client
│   │   │   └── client.py         # HTTP client with retry logic
│   │   └── utils/               # Utilities
│   │       ├── logger.py         # Structlog logger
│   │       └── prompt_loader.py  # Prompt file loader
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
│
├── cli-client/                    # CLI Client (Python)
│   ├── client.py                 # CLI interface
│   ├── requirements.txt
│   └── .env.example
│
├── README.md                      # This file
├── START_SERVICES.md              # Step-by-step startup guide
├── TESTING_GUIDE.md              # Testing instructions
├── QUICK_START.sh                # Automated startup script
└── docker-compose.yml             # Docker Compose (optional)
```

## 📡 API Documentation

### Health Check

```bash
GET /health
```

**Response:**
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

### Chat Stream (SSE)

```bash
POST /chat/stream
Content-Type: application/json

{
  "sessionId": "optional-session-id",
  "message": "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
}
```

**Response:** Server-Sent Events (SSE) stream

**Event Types:**
- `router` - Router decision
- `agent_response` - Agent response content
- `tool_call` - Tool invocation
- `history_saved` - Conversation saved
- `error` - Error message
- `done` - Stream complete

**Example SSE Events:**
```
event: router
data: {"type": "router", "content": "Routing to payment_agent...", "agent": "router"}

event: tool_call
data: {"type": "tool_call", "content": "Querying transaction database...", "agent": "payment"}

event: agent_response
data: {"type": "agent_response", "content": "Transaction Details:\n- Date: 2025-01-20\n...", "agent": "payment"}

event: done
data: {"type": "done"}
```

## 🗄️ Database Schema

### Transaction Table

Stores payment transaction records.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| date | Date | Transaction date (indexed) |
| time | String | Transaction time |
| amount | Decimal(10,2) | Transaction amount |
| senderAccountLastFour | String(4) | Last 4 digits of sender account (indexed) |
| senderName | String | Sender name |
| senderAccountFull | String | Full sender account number |
| recipientName | String | Recipient name |
| recipientAccount | String | Recipient account |
| status | Enum | SUCCESS, FAILED, PENDING, REVERSED (indexed) |
| transactionId | String | Unique transaction ID |
| description | String | Optional description |
| createdAt | DateTime | Record creation timestamp |

### ChatHistory Table

Stores conversation history for context.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| sessionId | String | Session identifier (indexed) |
| role | Enum | user, assistant, system |
| content | String | Message content |
| agentType | Enum | conversation, payment, router |
| metadata | JSON | Additional metadata |
| timestamp | DateTime | Message timestamp |
| createdAt | DateTime | Record creation timestamp |

## 🧪 Testing

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for comprehensive testing instructions.

### Quick Test

```bash
# 1. Start services (see START_SERVICES.md)

# 2. Test health endpoints
curl http://localhost:3000/health
curl http://localhost:8000/health

# 3. Test with CLI client
cd cli-client
python3 client.py

# Try these prompts:
# - "Hello, what can you help me with?"
# - "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234"
```

### Automated Tests

```bash
cd agent-service
python3 ../test_system.py
```

## 🐛 Troubleshooting

### Common Issues

**MCP Server won't start:**
- Check `DATABASE_URL` in `.env`
- Verify PostgreSQL is running
- Run `npm run prisma:generate`

**Agent Service can't connect to MCP:**
- Verify MCP server is running: `curl http://localhost:3000/health`
- Check `MCP_SERVER_URL` in agent service `.env`

**LLM errors:**
- Verify Azure OpenAI credentials
- Check API endpoint format (should end with `/`)
- Review LangSmith traces

**Port already in use:**
```bash
lsof -ti:3000 | xargs kill -9  # MCP Server
lsof -ti:8000 | xargs kill -9  # Agent Service
```

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for more troubleshooting tips.

## 🔮 Future Enhancements

### Production Readiness
- [ ] Authentication and authorization
- [ ] Rate limiting
- [ ] API versioning
- [ ] Comprehensive unit and integration tests
- [ ] CI/CD pipeline
- [ ] Docker Compose for easy deployment
- [ ] Kubernetes deployment configs

### Features
- [ ] Support for multiple transaction types
- [ ] Advanced query capabilities (date ranges, filters)
- [ ] Export transaction data
- [ ] Web UI interface
- [ ] Mobile app support
- [ ] Multi-language support
- [ ] Voice interface

### Performance
- [ ] Database connection pooling optimization
- [ ] Caching layer (Redis)
- [ ] Query optimization
- [ ] Load balancing
- [ ] Horizontal scaling

### Monitoring
- [ ] Prometheus metrics
- [ ] Grafana dashboards
- [ ] Alerting system
- [ ] Performance monitoring
- [ ] Error tracking (Sentry)

## 📚 Additional Documentation

- [DATABASE_SETUP.md](DATABASE_SETUP.md) - **Start here!** Database creation, migrations, and seed data setup
- [START_SERVICES.md](START_SERVICES.md) - Step-by-step startup guide with detailed instructions
- [TESTING_GUIDE.md](TESTING_GUIDE.md) - Comprehensive testing instructions and scenarios
- [LLM_PROVIDER_SETUP.md](LLM_PROVIDER_SETUP.md) - Guide for configuring Groq or Azure OpenAI
- [mcp-server/TROUBLESHOOTING.md](mcp-server/TROUBLESHOOTING.md) - MCP server specific troubleshooting

## 📄 License

ISC

## 👥 Contributing

This is a POC project. For production use, please refer to the "Future Enhancements" section for recommended improvements.

---

**Built with ❤️ using LangGraph, FastAPI, and TypeScript**

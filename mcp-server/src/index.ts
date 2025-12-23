import express, { Request, Response, NextFunction } from 'express';
import { config } from './config/index.js';
import logger from './utils/logger.js';
import { queryTransactions, QueryTransactionsParams } from './tools/transactions.js';
import { getChatHistory, saveChatMessage, SaveChatMessageParams } from './tools/chat-history.js';
import { Role, AgentType } from '@prisma/client';

const app = express();
const PORT = config.port;

// Middleware
app.use(express.json());
app.use((req: Request, res: Response, next: NextFunction) => {
  logger.info('client_connected', {
    method: req.method,
    path: req.path,
    ip: req.ip,
  });
  next();
});

// CORS configuration
app.use((req: Request, res: Response, next: NextFunction) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  if (req.method === 'OPTIONS') {
    return res.sendStatus(200);
  }
  next();
});

// Health check endpoint
app.get('/health', async (req: Request, res: Response) => {
  try {
    // Test database connection
    const prisma = (await import('./db/prisma.js')).default;
    await prisma.$queryRaw`SELECT 1`;
    
    res.json({
      status: 'healthy',
      service: 'mcp-server',
      timestamp: new Date().toISOString(),
    });
  } catch (error: any) {
    logger.error('health_check_failed', { error: error.message });
    res.status(503).json({
      status: 'unhealthy',
      service: 'mcp-server',
      error: error.message,
    });
  }
});

// Tool: Query transactions
app.post('/tools/query_transactions', async (req: Request, res: Response) => {
  try {
    const params: QueryTransactionsParams = req.body;
    
    logger.info('tool_registered', {
      tool: 'query_transactions',
      endpoint: '/tools/query_transactions',
    });

    const results = await queryTransactions(params);
    
    res.json({
      success: true,
      data: results,
      count: results.length,
    });
  } catch (error: any) {
    logger.error('tool_error', {
      tool: 'query_transactions',
      error: error.message,
      stack: error.stack,
    });
    
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Tool: Get chat history
app.get('/tools/chat_history/:sessionId', async (req: Request, res: Response) => {
  try {
    const { sessionId } = req.params;
    const limit = parseInt(req.query.limit as string || '20', 10);
    
    logger.info('tool_registered', {
      tool: 'get_chat_history',
      endpoint: '/tools/chat_history/:sessionId',
    });

    const results = await getChatHistory(sessionId, limit);
    
    res.json({
      success: true,
      data: results,
      count: results.length,
    });
  } catch (error: any) {
    logger.error('tool_error', {
      tool: 'get_chat_history',
      error: error.message,
      stack: error.stack,
    });
    
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Tool: Save chat message
app.post('/tools/save_chat_message', async (req: Request, res: Response) => {
  try {
    const params: SaveChatMessageParams = req.body;
    
    // Validate required fields
    if (!params.sessionId || !params.role || !params.content || !params.agentType) {
      return res.status(400).json({
        success: false,
        error: 'Missing required fields: sessionId, role, content, agentType',
      });
    }

    // Validate enum values
    if (!Object.values(Role).includes(params.role)) {
      return res.status(400).json({
        success: false,
        error: `Invalid role. Must be one of: ${Object.values(Role).join(', ')}`,
      });
    }

    if (!Object.values(AgentType).includes(params.agentType)) {
      return res.status(400).json({
        success: false,
        error: `Invalid agentType. Must be one of: ${Object.values(AgentType).join(', ')}`,
      });
    }
    
    logger.info('tool_registered', {
      tool: 'save_chat_message',
      endpoint: '/tools/save_chat_message',
    });

    const result = await saveChatMessage(params);
    
    res.json({
      success: true,
      data: result,
    });
  } catch (error: any) {
    logger.error('tool_error', {
      tool: 'save_chat_message',
      error: error.message,
      stack: error.stack,
    });
    
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Error handling middleware
app.use((err: Error, req: Request, res: Response, next: NextFunction) => {
  logger.error('unhandled_error', {
    error: err.message,
    stack: err.stack,
    path: req.path,
  });
  
  res.status(500).json({
    success: false,
    error: 'Internal server error',
  });
});

// 404 handler
app.use((req: Request, res: Response) => {
  res.status(404).json({
    success: false,
    error: 'Endpoint not found',
  });
});

// Start server
const server = app.listen(PORT, () => {
  server.timeout = 60000; // 60 seconds timeout for requests
  logger.info('mcp_server_started', {
    port: PORT,
    environment: config.nodeEnv,
    message: `MCP Server running on port ${PORT}`,
  });
});

// Graceful shutdown
process.on('SIGTERM', () => {
  logger.info('mcp_server_shutting_down', { message: 'Received SIGTERM, shutting down gracefully' });
  process.exit(0);
});

process.on('SIGINT', () => {
  logger.info('mcp_server_shutting_down', { message: 'Received SIGINT, shutting down gracefully' });
  process.exit(0);
});


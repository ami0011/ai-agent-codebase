import prisma from '../db/prisma.js';
import logger from '../utils/logger.js';
import { AgentType, Role } from '@prisma/client';

export interface ChatHistoryEntry {
  id: string;
  sessionId: string;
  role: Role;
  content: string;
  agentType: AgentType;
  metadata: any;
  timestamp: string;
  createdAt: string;
}

export interface SaveChatMessageParams {
  sessionId: string;
  role: Role;
  content: string;
  agentType: AgentType;
  metadata?: any;
}

export async function getChatHistory(
  sessionId: string,
  limit: number = 20
): Promise<ChatHistoryEntry[]> {
  const startTime = Date.now();

  logger.info('tool_invoked', {
    tool: 'get_chat_history',
    sessionId,
    limit,
  });

  try {
    logger.info('db_query_executed', {
      tool: 'get_chat_history',
      sessionId,
    });

    const messages = await prisma.chatHistory.findMany({
      where: {
        sessionId,
      },
      orderBy: {
        timestamp: 'asc',
      },
      take: limit,
    });

    const duration = Date.now() - startTime;
    const results = messages.map((msg) => ({
      id: msg.id,
      sessionId: msg.sessionId,
      role: msg.role,
      content: msg.content,
      agentType: msg.agentType,
      metadata: msg.metadata,
      timestamp: msg.timestamp.toISOString(),
      createdAt: msg.createdAt.toISOString(),
    }));

    logger.info('tool_completed', {
      tool: 'get_chat_history',
      duration,
      resultCount: results.length,
    });

    return results;
  } catch (error: any) {
    const duration = Date.now() - startTime;
    logger.error('db_error', {
      tool: 'get_chat_history',
      error: error.message,
      stack: error.stack,
      duration,
    });
    throw error;
  }
}

export async function saveChatMessage(params: SaveChatMessageParams): Promise<ChatHistoryEntry> {
  const startTime = Date.now();

  logger.info('tool_invoked', {
    tool: 'save_chat_message',
    sessionId: params.sessionId,
    role: params.role,
    agentType: params.agentType,
  });

  try {
    logger.info('db_query_executed', {
      tool: 'save_chat_message',
      sessionId: params.sessionId,
    });

    const message = await prisma.chatHistory.create({
      data: {
        sessionId: params.sessionId,
        role: params.role,
        content: params.content,
        agentType: params.agentType,
        metadata: params.metadata || {},
      },
    });

    const duration = Date.now() - startTime;
    const result = {
      id: message.id,
      sessionId: message.sessionId,
      role: message.role,
      content: message.content,
      agentType: message.agentType,
      metadata: message.metadata,
      timestamp: message.timestamp.toISOString(),
      createdAt: message.createdAt.toISOString(),
    };

    logger.info('tool_completed', {
      tool: 'save_chat_message',
      duration,
      messageId: result.id,
    });

    return result;
  } catch (error: any) {
    const duration = Date.now() - startTime;
    logger.error('db_error', {
      tool: 'save_chat_message',
      error: error.message,
      stack: error.stack,
      duration,
    });
    throw error;
  }
}


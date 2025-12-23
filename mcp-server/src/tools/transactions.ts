import prisma from '../db/prisma.js';
import logger from '../utils/logger.js';

export interface QueryTransactionsParams {
  date?: string;
  time?: string;
  amount?: number;
  senderAccountLastFour?: string;
}

export interface TransactionResult {
  id: string;
  date: string;
  time: string;
  amount: string;
  senderAccountLastFour: string;
  senderName: string;
  senderAccountFull: string;
  recipientName: string;
  recipientAccount: string;
  status: string;
  transactionId: string;
  description: string | null;
}

export async function queryTransactions(params: QueryTransactionsParams): Promise<TransactionResult[]> {
  const startTime = Date.now();
  
  logger.info('tool_invoked', {
    tool: 'query_transactions',
    params: {
      date: params.date,
      time: params.time,
      amount: params.amount,
      senderAccountLastFour: params.senderAccountLastFour ? '****' : undefined,
    }
  });

  try {
    // Build Prisma query with partial matching
    const where: any = {};

    if (params.date) {
      const dateObj = new Date(params.date);
      const startOfDay = new Date(dateObj.setHours(0, 0, 0, 0));
      const endOfDay = new Date(dateObj.setHours(23, 59, 59, 999));
      where.date = {
        gte: startOfDay,
        lte: endOfDay,
      };
    }

    if (params.time) {
      // Match time string (partial match)
      // Handle both HH:MM and HH:MM:SS formats
      // If query is "14:15", match "14:15:22" or "14:15"
      // Use startsWith to match beginning of time string
      const timeQuery = params.time.length === 5 ? params.time : params.time.substring(0, 5); // Use HH:MM for matching
      where.time = {
        startsWith: timeQuery,  // Use startsWith instead of contains for better matching
      };
    }

    if (params.amount !== undefined) {
      // Match amount with tolerance for decimal precision issues
      // PostgreSQL Decimal types need careful comparison
      const amountValue = typeof params.amount === 'string' ? parseFloat(params.amount) : params.amount;
      // Use range matching to handle decimal precision (e.g., 89.99 vs 89.9900000)
      where.amount = {
        gte: amountValue - 0.001,  // Allow small tolerance
        lte: amountValue + 0.001,
      };
    }

    if (params.senderAccountLastFour) {
      where.senderAccountLastFour = params.senderAccountLastFour;
    }

    logger.info('db_query_executed', {
      tool: 'query_transactions',
      where,
    });

    const transactions = await prisma.transaction.findMany({
      where,
      orderBy: {
        date: 'desc',
      },
    });

    const duration = Date.now() - startTime;
    const results = transactions.map((tx) => ({
      id: tx.id,
      date: tx.date.toISOString().split('T')[0],
      time: tx.time,
      amount: tx.amount.toString(),
      senderAccountLastFour: tx.senderAccountLastFour,
      senderName: tx.senderName,
      senderAccountFull: tx.senderAccountFull,
      recipientName: tx.recipientName,
      recipientAccount: tx.recipientAccount,
      status: tx.status,
      transactionId: tx.transactionId,
      description: tx.description,
    }));

    logger.info('tool_completed', {
      tool: 'query_transactions',
      duration,
      resultCount: results.length,
    });

    return results;
  } catch (error: any) {
    const duration = Date.now() - startTime;
    logger.error('db_error', {
      tool: 'query_transactions',
      error: error.message,
      stack: error.stack,
      duration,
    });
    throw error;
  }
}


import { PrismaClient } from '@prisma/client';
import logger from '../utils/logger.js';

// PrismaClient singleton with connection pooling
let prisma: PrismaClient;

declare global {
  // eslint-disable-next-line no-var
  var __prisma: PrismaClient | undefined;
}

if (process.env.NODE_ENV === 'production') {
  prisma = new PrismaClient({
    log: ['error', 'warn'],
  });
} else {
  if (!global.__prisma) {
    global.__prisma = new PrismaClient({
      log: ['query', 'error', 'warn'],
    });
  }
  prisma = global.__prisma;
}

// Handle connection errors
prisma.$connect()
  .then(() => {
    logger.info('mcp_server_prisma_connected', { message: 'Prisma client connected successfully' });
  })
  .catch((error) => {
    logger.error('mcp_server_prisma_connection_error', { 
      error: error.message,
      stack: error.stack 
    });
    throw error;
  });

// Graceful shutdown
process.on('beforeExit', async () => {
  await prisma.$disconnect();
  logger.info('mcp_server_prisma_disconnected', { message: 'Prisma client disconnected' });
});

export default prisma;


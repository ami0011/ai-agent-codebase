# Database Setup Guide

This guide will help you set up the PostgreSQL database, create tables, and seed sample data.

## Prerequisites

- PostgreSQL installed and running
- `psql` command-line tool available
- Access to create databases

## Step 1: Create PostgreSQL Database

### Option A: Using psql Command Line

```bash
# Connect to PostgreSQL (default user is usually 'postgres')
psql -U postgres

# Create database
CREATE DATABASE payment_db;

# Or create with specific schema
CREATE DATABASE payment_db WITH ENCODING 'UTF8';

# Exit psql
\q
```

### Option B: Using Connection String Format

If you want to use the exact connection string format mentioned:
```bash
# Connect to PostgreSQL
psql -U postgres

# Create database (if it doesn't exist)
CREATE DATABASE postgres;

# The schema 'public' is the default schema, so you can use:
# postgresql://postgres@localhost:5432/postgres?schema=public
```

**Note:** The connection string `postgresql://postgres@localhost:5432/postgres?schema=public` uses the default `postgres` database. You can also create a dedicated database like `payment_db` as shown above.

## Step 2: Configure Environment Variable

Update `mcp-server/.env` with your database connection:

```env
# Option 1: Using default postgres database
DATABASE_URL="postgresql://postgres@localhost:5432/postgres?schema=public"

# Option 2: Using dedicated payment_db database
DATABASE_URL="postgresql://postgres:password@localhost:5432/payment_db?schema=public"

# Option 3: With password (if you set one)
DATABASE_URL="postgresql://postgres:yourpassword@localhost:5432/payment_db?schema=public"
```

**Important:** Replace `password` with your actual PostgreSQL password if you have one set.

## Step 3: Run Prisma Migrations

This will create all tables based on the Prisma schema:

```bash
cd mcp-server

# Generate Prisma client first
npm run prisma:generate
# OR: yarn prisma:generate

# Run migrations to create tables
npm run prisma:migrate
# OR: yarn prisma:migrate

# When prompted, enter a migration name (e.g., "init")
# This will create:
# - Transaction table
# - ChatHistory table
# - All indexes and constraints
```

**Expected Output:**
```
✔ Migration created at prisma/migrations/20240101000000_init/migration.sql
✔ Database migrated successfully
```

## Step 4: Verify Tables Created

```bash
# Connect to your database
psql -U postgres -d payment_db
# OR: psql -U postgres -d postgres

# List tables
\dt

# You should see:
# - Transaction
# - ChatHistory

# Check Transaction table structure
\d "Transaction"

# Check ChatHistory table structure
\d "ChatHistory"

# Exit
\q
```

## Step 5: Seed Sample Data

### Option A: Using Prisma Studio (Interactive)

```bash
cd mcp-server
npm run prisma:studio
# OR: yarn prisma:studio
```

This opens a web interface at `http://localhost:5555` where you can manually add transaction data.

### Option B: Using SQL Script

Create a file `mcp-server/seed.sql`:

```sql
-- Insert sample transactions
INSERT INTO "Transaction" (
  id, date, time, amount, "senderAccountLastFour", 
  "senderName", "senderAccountFull", "recipientName", 
  "recipientAccount", status, "transactionId", description, "createdAt"
) VALUES
  (
    gen_random_uuid(),
    '2024-12-19'::date,
    '14:15:22',
    89.99,
    '4567',
    'Emily Taylor',
    '****-****-4567',
    'Target',
    '****-1234',
    'SUCCESS',
    'TXN2024121901',
    'Home supplies',
    NOW()
  ),
  (
    gen_random_uuid(),
    '2024-12-20'::date,
    '10:30:00',
    150.50,
    '1234',
    'John Doe',
    '****-****-1234',
    'Amazon',
    '****-5678',
    'SUCCESS',
    'TXN2024122001',
    'Online purchase',
    NOW()
  ),
  (
    gen_random_uuid(),
    '2024-12-20'::date,
    '16:45:15',
    75.25,
    '1234',
    'John Doe',
    '****-****-1234',
    'Starbucks',
    '****-9012',
    'SUCCESS',
    'TXN2024122002',
    'Coffee and snacks',
    NOW()
  ),
  (
    gen_random_uuid(),
    '2024-12-21'::date,
    '09:20:00',
    200.00,
    '7890',
    'Sarah Smith',
    '****-****-7890',
    'Best Buy',
    '****-3456',
    'PENDING',
    'TXN2024122101',
    'Electronics purchase',
    NOW()
  ),
  (
    gen_random_uuid(),
    '2024-12-21'::date,
    '14:30:00',
    45.99,
    '4567',
    'Emily Taylor',
    '****-****-4567',
    'Walmart',
    '****-7890',
    'SUCCESS',
    'TXN2024122102',
    'Groceries',
    NOW()
  );

-- Verify data inserted
SELECT COUNT(*) FROM "Transaction";
```

Then run:

```bash
# Using psql
psql -U postgres -d payment_db -f mcp-server/seed.sql
# OR: psql -U postgres -d postgres -f mcp-server/seed.sql

# Or connect and run manually
psql -U postgres -d payment_db
\i mcp-server/seed.sql
```

### Option C: Using Node.js Seed Script

Create `mcp-server/prisma/seed.ts`:

```typescript
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
  console.log('Seeding database...');

  // Clear existing data (optional)
  await prisma.transaction.deleteMany({});
  await prisma.chatHistory.deleteMany({});

  // Insert sample transactions
  const transactions = [
    {
      date: new Date('2024-12-19'),
      time: '14:15:22',
      amount: 89.99,
      senderAccountLastFour: '4567',
      senderName: 'Emily Taylor',
      senderAccountFull: '****-****-4567',
      recipientName: 'Target',
      recipientAccount: '****-1234',
      status: 'SUCCESS' as const,
      transactionId: 'TXN2024121901',
      description: 'Home supplies',
    },
    {
      date: new Date('2024-12-20'),
      time: '10:30:00',
      amount: 150.50,
      senderAccountLastFour: '1234',
      senderName: 'John Doe',
      senderAccountFull: '****-****-1234',
      recipientName: 'Amazon',
      recipientAccount: '****-5678',
      status: 'SUCCESS' as const,
      transactionId: 'TXN2024122001',
      description: 'Online purchase',
    },
    {
      date: new Date('2024-12-20'),
      time: '16:45:15',
      amount: 75.25,
      senderAccountLastFour: '1234',
      senderName: 'John Doe',
      senderAccountFull: '****-****-1234',
      recipientName: 'Starbucks',
      recipientAccount: '****-9012',
      status: 'SUCCESS' as const,
      transactionId: 'TXN2024122002',
      description: 'Coffee and snacks',
    },
    {
      date: new Date('2024-12-21'),
      time: '09:20:00',
      amount: 200.00,
      senderAccountLastFour: '7890',
      senderName: 'Sarah Smith',
      senderAccountFull: '****-****-7890',
      recipientName: 'Best Buy',
      recipientAccount: '****-3456',
      status: 'PENDING' as const,
      transactionId: 'TXN2024122101',
      description: 'Electronics purchase',
    },
    {
      date: new Date('2024-12-21'),
      time: '14:30:00',
      amount: 45.99,
      senderAccountLastFour: '4567',
      senderName: 'Emily Taylor',
      senderAccountFull: '****-****-4567',
      recipientName: 'Walmart',
      recipientAccount: '****-7890',
      status: 'SUCCESS' as const,
      transactionId: 'TXN2024122102',
      description: 'Groceries',
    },
  ];

  for (const tx of transactions) {
    await prisma.transaction.create({ data: tx });
  }

  console.log(`✅ Seeded ${transactions.length} transactions`);
}

main()
  .catch((e) => {
    console.error('Error seeding database:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
```

Add to `mcp-server/package.json`:
```json
"prisma": {
  "seed": "tsx prisma/seed.ts"
}
```

Then run:
```bash
cd mcp-server
npx prisma db seed
```

## Step 6: Verify Seed Data

```bash
# Connect to database
psql -U postgres -d payment_db

# Check transaction count
SELECT COUNT(*) FROM "Transaction";

# View sample transactions
SELECT "transactionId", date, time, amount, "senderName", status 
FROM "Transaction" 
ORDER BY date DESC, time DESC 
LIMIT 5;

# Exit
\q
```

## Troubleshooting

### Database Connection Error

**Error:** `Connection refused` or `password authentication failed`

**Solutions:**
1. Check PostgreSQL is running:
   ```bash
   # macOS
   brew services list | grep postgresql
   
   # Linux
   sudo systemctl status postgresql
   ```

2. Check connection string format:
   ```env
   # Without password
   DATABASE_URL="postgresql://postgres@localhost:5432/postgres?schema=public"
   
   # With password
   DATABASE_URL="postgresql://postgres:password@localhost:5432/postgres?schema=public"
   ```

3. Test connection:
   ```bash
   psql -U postgres -d postgres
   ```

### Migration Errors

**Error:** `Migration failed` or `Table already exists`

**Solutions:**
1. Reset database (⚠️ **WARNING:** This deletes all data):
   ```bash
   cd mcp-server
   npx prisma migrate reset
   ```

2. Or manually drop tables:
   ```sql
   DROP TABLE IF EXISTS "Transaction" CASCADE;
   DROP TABLE IF EXISTS "ChatHistory" CASCADE;
   ```

### Seed Script Errors

**Error:** `Cannot find module` or TypeScript errors

**Solutions:**
1. Make sure Prisma client is generated:
   ```bash
   npm run prisma:generate
   ```

2. Install TypeScript dependencies:
   ```bash
   npm install -D tsx typescript @types/node
   ```

## Quick Reference

```bash
# 1. Create database
psql -U postgres -c "CREATE DATABASE payment_db;"

# 2. Set DATABASE_URL in mcp-server/.env
DATABASE_URL="postgresql://postgres@localhost:5432/payment_db?schema=public"

# 3. Generate Prisma client
cd mcp-server && npm run prisma:generate

# 4. Run migrations
npm run prisma:migrate

# 5. Seed data (using SQL)
psql -U postgres -d payment_db -f seed.sql

# 6. Verify
psql -U postgres -d payment_db -c "SELECT COUNT(*) FROM \"Transaction\";"
```

## Next Steps

After setting up the database:
1. Start MCP Server: See [START_SERVICES.md](START_SERVICES.md)
2. Test database connection: `curl http://localhost:3000/health`
3. Query transactions: Use the CLI client or API


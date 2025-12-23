-- Seed script for Payment Agent System
-- Run with: psql -U postgres -d payment_db -f seed.sql
-- OR: psql -U postgres -d postgres -f seed.sql

-- Clear existing data (optional - uncomment if you want to reset)
-- DELETE FROM "Transaction";
-- DELETE FROM "ChatHistory";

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
  ),
  (
    gen_random_uuid(),
    '2024-12-22'::date,
    '11:15:00',
    299.99,
    '1234',
    'John Doe',
    '****-****-1234',
    'Apple Store',
    '****-1111',
    'SUCCESS',
    'TXN2024122201',
    'iPhone accessories',
    NOW()
  ),
  (
    gen_random_uuid(),
    '2024-12-22'::date,
    '18:00:00',
    25.00,
    '4567',
    'Emily Taylor',
    '****-****-4567',
    'Uber',
    '****-2222',
    'SUCCESS',
    'TXN2024122202',
    'Ride share',
    NOW()
  );

-- Verify data inserted
SELECT 
  COUNT(*) as total_transactions,
  COUNT(DISTINCT "senderAccountLastFour") as unique_accounts,
  SUM(amount) as total_amount
FROM "Transaction";

-- Display sample transactions
SELECT 
  "transactionId",
  date,
  time,
  amount,
  "senderName",
  "recipientName",
  status
FROM "Transaction"
ORDER BY date DESC, time DESC
LIMIT 10;


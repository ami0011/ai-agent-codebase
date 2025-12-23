# MCP Server Troubleshooting

## Port 3000 Already in Use Error

**Error:**
```
Error: listen EADDRINUSE: address already in use :::3000
```

**Solution:**

### Option 1: Kill Process on Port 3000
```bash
# Find process using port 3000
lsof -i :3000

# Kill the process
lsof -ti:3000 | xargs kill -9

# Verify port is free
lsof -i :3000  # Should return nothing
```

### Option 2: Use Different Port
Edit `mcp-server/.env`:
```env
PORT=3001
```

And update `agent-service/.env`:
```env
MCP_SERVER_URL=http://localhost:3001
```

## Node.js v24 Compatibility Issue

**Error:**
```
Failed running 'src/index.ts'
```

**Solution:**
The scripts now use `tsx` instead of `ts-node/esm` loader, which works better with Node.js v24+.

If you still have issues:
1. Make sure `tsx` is installed: `yarn add -D tsx` or `npm install -D tsx`
2. Use the build approach instead:
   ```bash
   yarn build
   node dist/index.js
   ```

## Yarn vs NPM

Both work! The package.json scripts are compatible with both:
- `yarn dev` or `npm run dev`
- `yarn start` or `npm start`
- `yarn build` or `npm run build`

## Prisma Client Not Generated

**Error:**
```
Cannot find module '@prisma/client'
```

**Solution:**
```bash
cd mcp-server
yarn prisma:generate
# OR: npm run prisma:generate
```

## Database Connection Issues

**Error:**
```
Prisma client connection error
```

**Solution:**
1. Check `DATABASE_URL` in `.env` file
2. Verify database is running
3. Test connection:
   ```bash
   yarn prisma:studio
   ```

## Watch Mode Not Working

If `yarn dev` doesn't auto-reload on file changes:
- Make sure you're using `tsx watch` (already in package.json)
- Check file permissions
- Try restarting the server


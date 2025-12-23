"""
MCP Client singleton instance.
Thread-safe initialization on first import.
"""
import asyncio
from typing import Optional
from .client import MCPClient
from ..config.settings import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)

# Singleton instance
_mcp_client: Optional[MCPClient] = None
_lock = asyncio.Lock()


async def get_mcp_client() -> MCPClient:
    """
    Get or create MCP client singleton instance.
    Thread-safe initialization.
    
    Returns:
        MCPClient instance
    """
    global _mcp_client
    
    if _mcp_client is None:
        async with _lock:
            if _mcp_client is None:
                _mcp_client = MCPClient(base_url=settings.MCP_SERVER_URL)
                logger.info("mcp_client_singleton_created", base_url=settings.MCP_SERVER_URL)
    
    return _mcp_client


def get_mcp_client_sync() -> MCPClient:
    """
    Get MCP client instance (synchronous wrapper).
    Creates instance if it doesn't exist.
    
    Returns:
        MCPClient instance
    """
    global _mcp_client
    
    if _mcp_client is None:
        _mcp_client = MCPClient(base_url=settings.MCP_SERVER_URL)
        logger.info("mcp_client_singleton_created_sync", base_url=settings.MCP_SERVER_URL)
    
    return _mcp_client


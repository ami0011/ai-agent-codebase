import httpx
import asyncio
from typing import Dict, List, Any, Optional
from ..config.settings import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class MCPClient:
    """
    HTTP-based MCP client for communicating with MCP server.
    Implements retry logic, connection pooling, and error handling.
    """
    
    def __init__(self, base_url: str = None):
        """
        Initialize MCP client.
        
        Args:
            base_url: MCP server base URL (defaults to settings.MCP_SERVER_URL)
        """
        self.base_url = base_url or settings.MCP_SERVER_URL
        self._client: Optional[httpx.AsyncClient] = None
        self._connection_timeout = 60.0  # Increased from 30.0 to handle slow database queries
        self._max_retries = 3
        self._retry_delays = [1, 2, 4]  # Exponential backoff in seconds
        
        logger.info("mcp_client_initialized", base_url=self.base_url, timeout=self._connection_timeout)
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client instance."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self._connection_timeout,
                base_url=self.base_url
            )
            logger.info("mcp_connection_established", base_url=self.base_url)
        return self._client
    
    async def _call_with_retry(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> httpx.Response:
        """
        Make HTTP call with retry logic and exponential backoff.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional arguments for httpx request
            
        Returns:
            HTTP response
            
        Raises:
            httpx.HTTPError: If all retries fail
        """
        client = await self._get_client()
        last_error = None
        
        for attempt in range(self._max_retries):
            try:
                start_time = asyncio.get_event_loop().time()
                
                logger.info("mcp_call_started", method=method, endpoint=endpoint, attempt=attempt + 1, max_retries=self._max_retries)
                
                response = await client.request(method, endpoint, **kwargs)
                
                duration = asyncio.get_event_loop().time() - start_time
                
                logger.info("mcp_call_completed", method=method, endpoint=endpoint, status_code=response.status_code, duration=duration)
                
                # Raise exception for HTTP errors
                response.raise_for_status()
                return response
                
            except httpx.TimeoutException as e:
                last_error = e
                duration = asyncio.get_event_loop().time() - start_time
                logger.warning("mcp_call_timeout", method=method, endpoint=endpoint, attempt=attempt + 1, duration=duration, error=str(e))
                
            except httpx.HTTPStatusError as e:
                # Don't retry on client errors (4xx)
                if 400 <= e.response.status_code < 500:
                    logger.error("mcp_call_client_error", method=method, endpoint=endpoint, status_code=e.response.status_code, error=str(e))
                    raise
                
                # Retry on server errors (5xx)
                last_error = e
                logger.warning("mcp_call_server_error", method=method, endpoint=endpoint, status_code=e.response.status_code, attempt=attempt + 1, error=str(e))
                
            except httpx.RequestError as e:
                last_error = e
                logger.warning("mcp_call_network_error", method=method, endpoint=endpoint, attempt=attempt + 1, error=str(e))
            
            # Wait before retry (except on last attempt)
            if attempt < self._max_retries - 1:
                delay = self._retry_delays[attempt]
                logger.info("mcp_call_retrying", method=method, endpoint=endpoint, delay=delay, next_attempt=attempt + 2)
                await asyncio.sleep(delay)
        
        # All retries failed
        logger.error("mcp_call_failed", method=method, endpoint=endpoint, max_retries=self._max_retries, error=str(last_error) if last_error else "Unknown error")
        raise httpx.HTTPError(f"MCP call failed after {self._max_retries} retries: {last_error}")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call an MCP tool via HTTP POST.
        
        Args:
            tool_name: Name of the tool (e.g., "query_transactions")
            arguments: Tool arguments as dictionary
            
        Returns:
            Tool response (can be list, dict, or other types depending on tool)
        """
        endpoint = f"/tools/{tool_name}"
        
        try:
            response = await self._call_with_retry(
                "POST",
                endpoint,
                json=arguments
            )
            
            result = response.json()
            
            if not result.get("success", False):
                raise ValueError(f"Tool call failed: {result.get('error', 'Unknown error')}")
            
            return result.get("data", {})
            
        except Exception as e:
            logger.error("mcp_tool_call_error", tool_name=tool_name, error=str(e), error_type=type(e).__name__)
            raise
    
    async def get_chat_history(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get chat history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of messages to return
            
        Returns:
            List of chat history entries
        """
        endpoint = f"/tools/chat_history/{session_id}?limit={limit}"
        
        try:
            response = await self._call_with_retry("GET", endpoint)
            result = response.json()
            
            if not result.get("success", False):
                raise ValueError(f"Failed to get chat history: {result.get('error', 'Unknown error')}")
            
            return result.get("data", [])
            
        except Exception as e:
            logger.error("mcp_get_chat_history_error", session_id=session_id, error=str(e))
            raise
    
    async def save_chat_message(
        self,
        session_id: str,
        role: str,
        content: str,
        agent_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Save a chat message to the database.
        
        Args:
            session_id: Session identifier
            role: Message role (user, assistant, system)
            content: Message content
            agent_type: Agent type (router, conversation, payment)
            metadata: Optional metadata dictionary
            
        Returns:
            Saved message entry
        """
        endpoint = "/tools/save_chat_message"
        payload = {
            "sessionId": session_id,
            "role": role,
            "content": content,
            "agentType": agent_type,
            "metadata": metadata or {}
        }
        
        try:
            response = await self._call_with_retry(
                "POST",
                endpoint,
                json=payload
            )
            result = response.json()
            
            if not result.get("success", False):
                raise ValueError(f"Failed to save chat message: {result.get('error', 'Unknown error')}")
            
            return result.get("data", {})
            
        except Exception as e:
            logger.error("mcp_save_chat_message_error", session_id=session_id, role=role, agent_type=agent_type, error=str(e))
            raise
    
    async def disconnect(self):
        """Close HTTP client connection."""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.info("mcp_client_disconnected", base_url=self.base_url)
    
    async def health_check(self) -> bool:
        """
        Check if MCP server is healthy.
        
        Returns:
            True if server is healthy, False otherwise
        """
        try:
            response = await self._call_with_retry("GET", "/health")
            result = response.json()
            return result.get("status") == "healthy"
        except Exception:
            return False


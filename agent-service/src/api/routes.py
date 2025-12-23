from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from typing import Dict, Any
import httpx
import json
import uuid
from ..config.settings import settings
from ..utils.logger import get_logger
from ..models.schemas import ChatRequest
from ..agents.graph import get_agent_graph
from langchain_core.messages import HumanMessage

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint that tests MCP connection and LLM availability.
    """
    health_status = {
        "status": "healthy",
        "service": "payment-agent-system",
        "checks": {}
    }
    
    # Test MCP server connection
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.MCP_SERVER_URL}/health")
            if response.status_code == 200:
                health_status["checks"]["mcp_server"] = "connected"
            else:
                health_status["checks"]["mcp_server"] = "unhealthy"
                health_status["status"] = "degraded"
    except Exception as e:
        logger.error("health_check_mcp_failed", error=str(e))
        health_status["checks"]["mcp_server"] = "disconnected"
        health_status["status"] = "degraded"
    
    # Test LLM availability (basic check)
    try:
        from ..config.llm import get_llm
        llm = get_llm()
        health_status["checks"]["llm"] = "available"
    except Exception as e:
        logger.error("health_check_llm_failed", error=str(e))
        health_status["checks"]["llm"] = "unavailable"
        health_status["status"] = "degraded"
    
    if health_status["status"] == "healthy":
        return health_status
    else:
        raise HTTPException(status_code=503, detail=health_status)


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    SSE streaming endpoint for chat interactions.
    Streams agent responses, router decisions, and tool calls in real-time.
    """
    # Generate session ID if not provided
    session_id = request.sessionId or str(uuid.uuid4())
    
    logger.info("api_request_received", endpoint="/chat/stream", session_id=session_id, message_length=len(request.message))
    
    async def generate_stream():
        try:
            # Get agent graph
            graph = get_agent_graph()
            
            # Initialize state
            from ..models.state import AgentState
            initial_state: AgentState = {
                "session_id": session_id,
                "messages": [HumanMessage(content=request.message)],
                "current_agent": "router",
                "extracted_params": {},
                "transaction_results": None,
                "error_message": None,
                "next_action": None
            }
            
            # Stream router decision
            yield {
                "event": "router",
                "data": json.dumps({
                    "type": "router",
                    "content": "Analyzing intent...",
                    "agent": "router"
                })
            }
            
            # Stream graph execution
            async for event in graph.astream(initial_state):
                # Process each node's output
                for node_name, node_output in event.items():
                    if node_name == "router":
                        # Router decision
                        next_action = node_output.get("next_action", "conversation_agent")
                        yield {
                            "event": "router",
                            "data": json.dumps({
                                "type": "router",
                                "content": f"Routing to {next_action}...",
                                "agent": "router",
                                "metadata": {"next_action": next_action}
                            })
                        }
                    
                    elif node_name == "conversation_agent":
                        # Conversation agent response
                        messages = node_output.get("messages", [])
                        if messages:
                            last_message = messages[-1]
                            content = last_message.content if hasattr(last_message, 'content') else str(last_message)
                            yield {
                                "event": "agent_response",
                                "data": json.dumps({
                                    "type": "agent_response",
                                    "content": content,
                                    "agent": "conversation"
                                })
                            }
                    
                    elif node_name == "payment_agent":
                        # Payment agent response
                        messages = node_output.get("messages", [])
                        if messages:
                            last_message = messages[-1]
                            content = last_message.content if hasattr(last_message, 'content') else str(last_message)
                            
                            # Check for tool calls
                            transaction_results = node_output.get("transaction_results")
                            if transaction_results:
                                yield {
                                    "event": "tool_call",
                                    "data": json.dumps({
                                        "type": "tool_call",
                                        "content": "Querying transaction database...",
                                        "agent": "payment",
                                        "metadata": {"tool": "get_transaction_details"}
                                    })
                                }
                            
                            yield {
                                "event": "agent_response",
                                "data": json.dumps({
                                    "type": "agent_response",
                                    "content": content,
                                    "agent": "payment",
                                    "metadata": {
                                        "transaction_results": transaction_results
                                    }
                                })
                            }
                    
                    elif node_name == "save_history":
                        # History saved
                        yield {
                            "event": "history_saved",
                            "data": json.dumps({
                                "type": "history_saved",
                                "content": "Conversation saved",
                                "agent": None
                            })
                        }
            
            # Stream completion
            yield {
                "event": "done",
                "data": json.dumps({
                    "type": "done",
                    "content": "",
                    "agent": None
                })
            }
            
        except Exception as e:
            logger.error("stream_error", session_id=session_id, error=str(e), error_type=type(e).__name__)
            yield {
                "event": "error",
                "data": json.dumps({
                    "type": "error",
                    "content": f"Error processing request: {str(e)}",
                    "agent": None
                })
            }
    
    return EventSourceResponse(generate_stream())


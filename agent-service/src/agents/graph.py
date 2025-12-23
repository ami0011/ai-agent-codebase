from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage
from typing import Dict, Any
from ..models.state import AgentState
from .router import router_node
from .conversation import conversation_agent_node
from .payment import payment_agent_node
from ..utils.logger import get_logger

logger = get_logger(__name__)


def save_history_node(state: AgentState) -> AgentState:
    """
    Save chat history node that persists messages to database.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state (unchanged, just saves history)
    """
    import asyncio
    
    logger.info("save_history_node_invoked", session_id=state["session_id"], message_count=len(state["messages"]))
    
    try:
        # Get last message (should be AI response)
        if state["messages"]:
            last_message = state["messages"][-1]
            
            # Determine role and agent type
            if isinstance(last_message, HumanMessage):
                role = "user"
                agent_type = "router"  # User messages are saved with router type
            else:
                role = "assistant"
                agent_type = state.get("current_agent", "conversation")
            
            # Get content
            content = last_message.content if hasattr(last_message, 'content') else str(last_message)
            
            # Save via MCP client
            mcp_client = get_mcp_client_sync()
            
            # Run async call
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(
                        lambda: asyncio.run(
                            mcp_client.save_chat_message(
                                session_id=state["session_id"],
                                role=role,
                                content=content,
                                agent_type=agent_type,
                                metadata={
                                    "transaction_results": state.get("transaction_results"),
                                    "error_message": state.get("error_message")
                                }
                            )
                        )
                    )
                    future.result(timeout=5)
            else:
                loop.run_until_complete(
                    mcp_client.save_chat_message(
                        session_id=state["session_id"],
                        role=role,
                        content=content,
                        agent_type=agent_type,
                        metadata={
                            "transaction_results": state.get("transaction_results"),
                            "error_message": state.get("error_message")
                        }
                    )
                )
            
            logger.info("chat_history_saved", session_id=state["session_id"], role=role, agent_type=agent_type)
            
    except Exception as e:
        logger.error("save_history_node_error", session_id=state["session_id"], error=str(e))
        # Don't fail the workflow if history save fails
    
    return state


def route_after_router(state: AgentState) -> str:
    """
    Conditional routing function after router node.
    
    Args:
        state: Current agent state
        
    Returns:
        Next node name
    """
    next_action = state.get("next_action", "conversation_agent")
    return next_action


def create_agent_graph() -> StateGraph:
    """
    Create and compile the LangGraph workflow.
    
    Returns:
        Compiled LangGraph graph
    """
    # Create state graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("router", router_node)
    workflow.add_node("conversation_agent", conversation_agent_node)
    workflow.add_node("payment_agent", payment_agent_node)
    workflow.add_node("save_history", save_history_node)
    
    # Set entry point
    workflow.set_entry_point("router")
    
    # Add conditional edges from router
    workflow.add_conditional_edges(
        "router",
        route_after_router,
        {
            "conversation_agent": "conversation_agent",
            "payment_agent": "payment_agent"
        }
    )
    
    # Add edges from agents to save_history
    workflow.add_edge("conversation_agent", "save_history")
    workflow.add_edge("payment_agent", "save_history")
    
    # Add edge from save_history to END
    workflow.add_edge("save_history", END)
    
    # Compile graph
    graph = workflow.compile()
    
    logger.info("agent_graph_created", nodes=["router", "conversation_agent", "payment_agent", "save_history"])
    
    return graph


def get_mcp_client_sync():
    """Helper to get MCP client synchronously."""
    from ..mcp_client import get_mcp_client_sync as _get_client
    return _get_client()


# Create graph instance (singleton)
_agent_graph = None


def get_agent_graph() -> StateGraph:
    """Get or create agent graph instance."""
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = create_agent_graph()
    return _agent_graph


async def process_message(session_id: str, message: str) -> Dict[str, Any]:
    """
    Process a user message through the agent graph.
    
    Args:
        session_id: Session identifier
        message: User message
        
    Returns:
        Dictionary with agent response and metadata
    """
    logger.info("agent_graph_invoked", session_id=session_id, message_length=len(message))
    
    # Get graph
    graph = get_agent_graph()
    
    # Initialize state
    initial_state: AgentState = {
        "session_id": session_id,
        "messages": [HumanMessage(content=message)],
        "current_agent": "router",
        "extracted_params": {},
        "transaction_results": None,
        "error_message": None,
        "next_action": None
    }
    
    # Invoke graph
    try:
        final_state = await graph.ainvoke(initial_state)
        
        # Extract response
        last_message = final_state["messages"][-1]
        response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        return {
            "content": response_content,
            "agent": final_state.get("current_agent", "unknown"),
            "session_id": session_id,
            "metadata": {
                "transaction_results": final_state.get("transaction_results"),
                "error_message": final_state.get("error_message")
            }
        }
        
    except Exception as e:
        logger.error("agent_graph_error", session_id=session_id, error=str(e), error_type=type(e).__name__)
        raise


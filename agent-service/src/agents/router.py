from langchain_core.messages import HumanMessage, SystemMessage
from ..models.state import AgentState
from ..config.llm import get_llm
from ..utils.prompt_loader import load_prompt
from ..utils.logger import get_logger

logger = get_logger(__name__)


def router_node(state: AgentState) -> AgentState:
    """
    Router agent node that analyzes user intent and routes to appropriate agent.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with routing decision
    """
    logger.info("router_node_invoked", session_id=state["session_id"], message_count=len(state["messages"]))
    
    try:
        # Load router prompt
        router_prompt = load_prompt("router_prompt")
        
        # Get last 5 messages for context
        recent_messages = state["messages"][-5:] if len(state["messages"]) > 5 else state["messages"]
        
        # Prepare messages for LLM
        messages = [
            SystemMessage(content=router_prompt)
        ] + recent_messages
        
        # Get LLM instance
        llm = get_llm()
        
        # Invoke LLM for routing decision
        response = llm.invoke(messages)
        routing_decision = response.content.strip().lower()
        
        # Parse routing decision
        if "payment_agent" in routing_decision or "payment" in routing_decision:
            next_agent = "payment_agent"
            current_agent = "payment"
        elif "conversation_agent" in routing_decision or "conversation" in routing_decision:
            next_agent = "conversation_agent"
            current_agent = "conversation"
        else:
            # Default to conversation agent if unclear
            logger.warning("router_ambiguous_decision", response=routing_decision, defaulting_to="conversation_agent")
            next_agent = "conversation_agent"
            current_agent = "conversation"
        
        logger.info("router_decision", session_id=state["session_id"], routing_decision=routing_decision, next_agent=next_agent, current_agent=current_agent)
        
        # Update state
        state["current_agent"] = current_agent
        state["next_action"] = next_agent
        
        return state
        
    except Exception as e:
        logger.error("router_node_error", session_id=state["session_id"], error=str(e), error_type=type(e).__name__)
        # Default to conversation agent on error
        state["current_agent"] = "conversation"
        state["next_action"] = "conversation_agent"
        state["error_message"] = f"Router error: {str(e)}"
        return state


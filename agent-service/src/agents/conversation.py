from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from ..models.state import AgentState
from ..config.llm import get_llm
from ..utils.prompt_loader import load_prompt
from ..utils.logger import get_logger

logger = get_logger(__name__)


def conversation_agent_node(state: AgentState) -> AgentState:
    """
    Conversation agent node that handles general chat and greetings.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with conversation response
    """
    logger.info("conversation_agent_node_invoked", session_id=state["session_id"], message_count=len(state["messages"]))
    
    try:
        # Load conversation prompt
        conversation_prompt = load_prompt("conversation_prompt")
        
        # Get LLM instance
        llm = get_llm()
        
        # Create prompt template with message history
        prompt = ChatPromptTemplate.from_messages([
            ("system", conversation_prompt),
            MessagesPlaceholder(variable_name="messages")
        ])
        
        # Create chain
        chain = prompt | llm
        
        # Invoke with message history
        response = chain.invoke({"messages": state["messages"]})
        
        # Extract response content
        response_content = response.content if hasattr(response, 'content') else str(response)
        
        logger.info("agent_response_generated", agent="conversation", session_id=state["session_id"], response_length=len(response_content))
        
        # Add AI message to state
        ai_message = AIMessage(content=response_content)
        state["messages"].append(ai_message)
        
        # Update state
        state["current_agent"] = "conversation"
        
        return state
        
    except Exception as e:
        logger.error("conversation_agent_node_error", session_id=state["session_id"], error=str(e), error_type=type(e).__name__)
        
        # Add error message
        error_response = "I apologize, but I'm having trouble processing your request right now. Please try again."
        ai_message = AIMessage(content=error_response)
        state["messages"].append(ai_message)
        state["error_message"] = str(e)
        
        return state


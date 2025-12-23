from langchain_core.messages import AIMessage
from langchain.agents import create_openai_tools_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from ..models.state import AgentState, extract_transaction_params, validate_transaction_params
from ..config.llm import get_llm
from ..utils.prompt_loader import load_prompt
from ..tools import PAYMENT_AGENT_TOOLS
from ..utils.logger import get_logger

logger = get_logger(__name__)


def payment_agent_node(state: AgentState) -> AgentState:
    """
    Payment agent node that handles transaction queries using tools.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with payment agent response
    """
    logger.info("payment_agent_node_invoked", session_id=state["session_id"], message_count=len(state["messages"]))
    
    try:
        # Load payment prompt
        payment_prompt = load_prompt("payment_prompt")
        
        # Extract parameters from last user message
        last_message = state["messages"][-1] if state["messages"] else None
        if last_message and hasattr(last_message, 'content'):
            extracted = extract_transaction_params(last_message.content)
            # Merge with existing extracted params
            for key, value in extracted.items():
                if value:
                    state["extracted_params"][key] = value
        
        # Check if we have all required parameters
        is_valid, missing_fields = validate_transaction_params(state["extracted_params"])
        
        # If we have all parameters, directly call the tool (more reliable than LLM function calling)
        if is_valid:
            logger.info("direct_tool_call", agent="payment", session_id=state["session_id"], params=state["extracted_params"])
            try:
                from ..tools.transaction_tool import get_transaction_details
                
                # Call tool using .invoke() with dictionary (correct way for LangChain tools)
                tool_result = get_transaction_details.invoke({
                    "date": state["extracted_params"]["date"],
                    "time": state["extracted_params"]["time"],
                    "amount": float(state["extracted_params"]["amount"]),
                    "sender_account_last_four": state["extracted_params"]["sender_account_last_four"]
                })
                
                logger.info("tool_call_success", agent="payment", session_id=state["session_id"], result_length=len(str(tool_result)), result_preview=str(tool_result)[:100])
                
                # Format the response nicely
                if isinstance(tool_result, str):
                    # Check if we got actual transaction data (not an error message)
                    if "Transaction Details:" in tool_result or "Date:" in tool_result:
                        # Success - we have transaction data
                        logger.info("transaction_found", agent="payment", session_id=state["session_id"])
                        result = {"output": tool_result, "intermediate_steps": [("get_transaction_details", tool_result)]}
                    elif "No transactions found" in tool_result or "Error" in tool_result or "unexpected" in tool_result.lower():
                        # No results - use error handler tool for better user experience
                        logger.info("no_transactions_found", agent="payment", session_id=state["session_id"])
                        from ..tools.error_handler_tool import handle_transaction_error
                        error_result = handle_transaction_error.invoke({
                            "error_type": "no_results",
                            "user_message": last_message.content if last_message and hasattr(last_message, 'content') else ""
                        })
                        result = {"output": error_result, "intermediate_steps": [("get_transaction_details", tool_result)]}
                    else:
                        # Unknown response format - return as is
                        result = {"output": tool_result, "intermediate_steps": [("get_transaction_details", tool_result)]}
                else:
                    result = {"output": str(tool_result), "intermediate_steps": [("get_transaction_details", tool_result)]}
            except Exception as tool_error:
                logger.error("direct_tool_error", session_id=state["session_id"], error=str(tool_error), error_type=type(tool_error).__name__, traceback=str(tool_error.__traceback__))
                result = {"output": f"I apologize, but I encountered an error while searching for your transaction. Please verify your details and try again.", "intermediate_steps": []}
        else:
            # Missing parameters - use LLM to ask for them
            logger.info("missing_params", agent="payment", session_id=state["session_id"], missing=missing_fields)
            
            # Get LLM instance
            llm = get_llm()
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", payment_prompt),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad")
            ])
            
            # Create agent with tools
            agent = create_openai_tools_agent(llm, PAYMENT_AGENT_TOOLS, prompt)
            
            # Create agent executor with better error handling
            agent_executor = AgentExecutor(
                agent=agent,
                tools=PAYMENT_AGENT_TOOLS,
                verbose=True,
                handle_parsing_errors=True,
                max_iterations=3,
                max_execution_time=20,
                return_intermediate_steps=True
            )
            
            # Prepare input
            user_input = last_message.content if last_message and hasattr(last_message, 'content') else ""
            user_input += f"\n\nNote: Missing parameters: {', '.join(missing_fields)}. Please ask the user for these in a friendly way."
            
            try:
                result = agent_executor.invoke({
                    "input": user_input,
                    "chat_history": state["messages"][:-1],  # All messages except the last one
                })
            except Exception as agent_error:
                logger.error("agent_executor_error", session_id=state["session_id"], error=str(agent_error), error_type=type(agent_error).__name__)
                # Fallback: simple message asking for missing parameters
                result = {"output": f"I need a few more details to find your transaction. Please provide: {', '.join(missing_fields)}.", "intermediate_steps": []}
        
        response_content = result.get("output", "I couldn't process your request. Please try again.")
        
        logger.info("agent_response_generated", agent="payment", session_id=state["session_id"], response_length=len(response_content), tools_used=result.get("intermediate_steps", []))
        
        # Add AI message to state
        ai_message = AIMessage(content=response_content)
        state["messages"].append(ai_message)
        
        # Update state
        state["current_agent"] = "payment"
        
        # Store transaction results if any tools were used
        if result.get("intermediate_steps"):
            # Extract transaction results from tool outputs
            state["transaction_results"] = [
                step[1] for step in result["intermediate_steps"]
                if isinstance(step[1], dict) or isinstance(step[1], str)
            ]
        
        return state
        
    except Exception as e:
        logger.error("payment_agent_node_error", session_id=state["session_id"], error=str(e), error_type=type(e).__name__)
        
        # Add error message
        error_response = "I apologize, but I'm having trouble processing your transaction query. Please try again or provide the transaction details again."
        ai_message = AIMessage(content=error_response)
        state["messages"].append(ai_message)
        state["error_message"] = str(e)
        
        return state


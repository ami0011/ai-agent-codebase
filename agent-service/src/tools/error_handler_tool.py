from langchain_core.tools import tool
from typing import Dict, Any
from ..utils.logger import get_logger

logger = get_logger(__name__)


@tool
def handle_transaction_error(
    error_type: str,
    context: Dict[str, Any] = None
) -> str:
    """
    Handle transaction-related errors and provide user-friendly error messages.
    
    This tool should be used when transaction queries fail or return unexpected results.
    It provides helpful guidance to users based on the type of error encountered.
    
    Args:
        error_type: Type of error encountered. Must be one of:
            - "no_results": No transactions found matching criteria
            - "multiple_results": Multiple transactions found (need more specificity)
            - "invalid_params": Invalid parameter format or missing required fields
            - "mcp_error": MCP server connection or execution error
        context: Optional dictionary with additional context information
            - For "multiple_results": may include "count" key
            - For "invalid_params": may include "param_name" and "expected_format" keys
            - For "mcp_error": may include "error_message" key
            
    Returns:
        User-friendly error message string
        
    Example:
        handle_transaction_error(
            error_type="no_results",
            context={}
        )
    """
    context = context or {}
    
    logger.info("tool_called", tool="handle_transaction_error", error_type=error_type, context=context)
    
    error_messages = {
        "no_results": """I couldn't find a transaction matching those details. Please double-check:
- Date (YYYY-MM-DD format, e.g., 2025-01-20)
- Time (HH:MM format, e.g., 14:30)
- Amount (exact decimal, e.g., 100.50)
- Last 4 digits of sender account (e.g., 1234)

Make sure the date and time are correct, and the amount matches exactly.""",
        
        "multiple_results": f"""I found {context.get('count', 'multiple')} transactions matching those details. Could you provide more specific information to narrow it down?

You could try:
- More precise time (if you only provided hour, try including minutes)
- Exact amount (if you rounded, try the exact amount)
- Additional details about the transaction if available""",
        
        "invalid_params": f"""The {context.get('param_name', 'parameter')} format seems incorrect. 

Expected format: {context.get('expected_format', 'Please check the format')}

Please provide:
- Date: YYYY-MM-DD (e.g., 2025-01-20)
- Time: HH:MM (e.g., 14:30)
- Amount: Positive decimal number (e.g., 100.50)
- Last 4 digits: Exactly 4 digits (e.g., 1234)""",
        
        "mcp_error": """I'm having trouble connecting to the database right now. Please try again in a moment.

If the problem persists, please check:
- Your internet connection
- That the service is available

You can also try rephrasing your request or providing the transaction details again."""
    }
    
    error_message = error_messages.get(
        error_type,
        "An unexpected error occurred. Please try again or provide more details about the transaction you're looking for."
    )
    
    logger.info("tool_completed", tool="handle_transaction_error", error_type=error_type, message_length=len(error_message))
    
    return error_message


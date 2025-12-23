from langchain_core.tools import tool
from typing import Dict, List, Any
from datetime import datetime
import asyncio
import concurrent.futures
from ..mcp_client import get_mcp_client_sync
from ..utils.logger import get_logger

logger = get_logger(__name__)


@tool
def get_transaction_details(
    date: str,
    time: str,
    amount: float,
    sender_account_last_four: str
) -> str:
    """
    Get transaction details from the database.
    
    This tool queries the transaction database using the provided parameters.
    All parameters are required for accurate matching.
    
    Args:
        date: Transaction date in YYYY-MM-DD format (e.g., "2025-01-20")
        time: Transaction time in HH:MM format (e.g., "14:30")
        amount: Transaction amount as a decimal number (e.g., 100.50)
        sender_account_last_four: Last 4 digits of sender account (e.g., "1234")
        
    Returns:
        Formatted string with transaction details, or error message if not found
        
    Example:
        get_transaction_details(
            date="2025-01-20",
            time="14:30",
            amount=100.50,
            sender_account_last_four="1234"
        )
    """
    # Validate parameters
    validation_errors = []
    
    # Validate date format
    try:
        datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        validation_errors.append("Date must be in YYYY-MM-DD format")
    
    # Validate time format
    try:
        datetime.strptime(time, '%H:%M')
    except ValueError:
        validation_errors.append("Time must be in HH:MM format")
    
    # Validate amount
    if amount <= 0:
        validation_errors.append("Amount must be positive")
    
    # Validate last 4 digits
    if not sender_account_last_four.isdigit() or len(sender_account_last_four) != 4:
        validation_errors.append("Sender account last four must be exactly 4 digits")
    
    if validation_errors:
        error_msg = f"Invalid parameters: {', '.join(validation_errors)}"
        logger.error("tool_validation_error", tool="get_transaction_details", errors=validation_errors)
        return error_msg
    
    logger.info("tool_called", tool="get_transaction_details", date=date, time=time, amount=amount, sender_account_last_four="****")
    
    try:
        # Get MCP client and call tool
        mcp_client = get_mcp_client_sync()
        
        # Run async call in sync context
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        if loop.is_running():
            # If loop is already running, use thread pool
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(
                    lambda: asyncio.run(
                        mcp_client.call_tool(
                            "query_transactions",
                            {
                                "date": date,
                                "time": time,
                                "amount": float(amount),
                                "senderAccountLastFour": sender_account_last_four
                            }
                        )
                    )
                )
                result = future.result(timeout=30)
        else:
            result = loop.run_until_complete(
                mcp_client.call_tool(
                    "query_transactions",
                    {
                        "date": date,
                        "time": time,
                        "amount": float(amount),
                        "senderAccountLastFour": sender_account_last_four
                    }
                )
            )
        
        # Handle results - result should be a list from MCP server
        if not isinstance(result, list):
            logger.error("tool_unexpected_result_type", tool="get_transaction_details", result_type=type(result).__name__)
            return "Error: Unexpected response format from database. Please try again."
        
        if len(result) == 0:
            logger.info("tool_completed", tool="get_transaction_details", result_count=0)
            # Return user-friendly error message (error handler tool will be called by agent if needed)
            return "No transactions found matching the provided criteria. Please verify the date, time, amount, and account details."
        
        if len(result) > 1:
            logger.info("tool_completed", tool="get_transaction_details", result_count=len(result))
            return f"Found {len(result)} transactions matching your criteria. Please provide more specific details to narrow down the search."
        
        # Format single result
        tx = result[0]
        formatted_result = f"""Transaction Details:
- Date: {tx.get('date', 'N/A')}
- Time: {tx.get('time', 'N/A')}
- Amount: ${tx.get('amount', 'N/A')}
- Sender: {tx.get('senderName', 'N/A')} (Account: ****{tx.get('senderAccountLastFour', 'N/A')})
- Recipient: {tx.get('recipientName', 'N/A')} ({tx.get('recipientAccount', 'N/A')})
- Status: {tx.get('status', 'N/A')}
- Transaction ID: {tx.get('transactionId', 'N/A')}"""
        
        if tx.get('description'):
            formatted_result += f"\n- Description: {tx.get('description')}"
        
        logger.info("tool_completed", tool="get_transaction_details", result_count=1, transaction_id=tx.get('transactionId'))
        
        return formatted_result
        
    except Exception as e:
        logger.error("tool_error", tool="get_transaction_details", error=str(e), error_type=type(e).__name__)
        # Return error message (error handler tool will be called by agent if needed)
        return f"Error retrieving transaction details: {str(e)}. Please try again or check your connection."


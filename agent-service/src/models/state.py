from typing import TypedDict, List, Optional, Dict, Literal
from langchain_core.messages import BaseMessage
import re
from datetime import datetime


class AgentState(TypedDict):
    session_id: str
    messages: List[BaseMessage]
    current_agent: Literal["router", "conversation", "payment"]
    extracted_params: Dict[str, Optional[str]]
    transaction_results: Optional[List[Dict]]
    error_message: Optional[str]
    next_action: Optional[str]


def extract_transaction_params(message: str) -> Dict[str, Optional[str]]:
    """
    Extract transaction parameters from user message using regex patterns.
    
    Args:
        message: User message text
        
    Returns:
        Dictionary with extracted parameters: date, time, amount, sender_account_last_four
    """
    params = {
        "date": None,
        "time": None,
        "amount": None,
        "sender_account_last_four": None
    }
    
    # Extract date (YYYY-MM-DD format)
    date_pattern = r'\b(\d{4}-\d{2}-\d{2})\b'
    date_match = re.search(date_pattern, message)
    if date_match:
        params["date"] = date_match.group(1)
    
    # Extract time (HH:MM format, handle HH:MM:SS by truncating seconds)
    time_pattern = r'\b(\d{1,2}):(\d{2})(?::\d{2})?\b'  # Matches HH:MM or HH:MM:SS
    time_match = re.search(time_pattern, message)
    if time_match:
        hours = time_match.group(1).zfill(2)
        minutes = time_match.group(2)
        params["time"] = f"{hours}:{minutes}"  # Always store as HH:MM
    
    # Extract amount (decimal number, may have $ sign)
    # Avoid matching dates (YYYY-MM-DD) or years
    # Look for amounts after keywords like "amount", "$", or standalone decimals
    amount_patterns = [
        r'amount\s*(?:of|is|:)?\s*\$?\s*(\d+\.?\d*)',  # "amount of 100.50" or "amount: 100.50"
        r'\$\s*(\d+\.?\d*)',  # "$100.50"
        r'(?<!-)(?<!:\d)\b(\d{1,3}\.\d{2})\b(?!\d)',  # Standalone decimal like "100.50" (not part of date/time)
    ]
    
    for pattern in amount_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            try:
                amount = float(match.group(1))
                # Reasonable amount range (avoid matching years like 2024, 2025)
                if 0.01 <= amount <= 999999.99:
                    params["amount"] = str(amount)
                    break
            except (ValueError, IndexError):
                continue
    
    # Extract last 4 digits (4 consecutive digits, but NOT dates/years)
    # Prioritize patterns that indicate account numbers
    last_four_patterns = [
        r'ending\s*(?:in|with|:)?\s*(\d{4})\b',  # "ending 1234" or "ending in 1234"
        r'account\s*(?:ending|last\s*4|:)?\s*(\d{4})\b',  # "account ending 1234"
        r'last\s*4[:\s]*(\d{4})\b',  # "last 4: 1234"
        r'\*\*\*\*(\d{4})\b',  # ****1234 format
        r'(?<!-)(?<!:\d)\b(\d{4})\b(?!-\d)',  # Any 4 digits NOT part of date (YYYY-MM-DD) or time (HH:MM:SS)
    ]
    
    # First, extract date and time to exclude them
    date_time_digits = set()
    if params["date"]:
        # Extract year from date
        date_year_match = re.search(r'(\d{4})-\d{2}-\d{2}', params["date"])
        if date_year_match:
            date_time_digits.add(date_year_match.group(1))
    
    for pattern in last_four_patterns:
        matches = re.finditer(pattern, message, re.IGNORECASE)
        for match in matches:
            digits = match.group(1)
            if len(digits) == 4 and digits.isdigit():
                # Skip if it's a year (likely 1900-2100 range)
                year = int(digits)
                if 1900 <= year <= 2100 and digits in date_time_digits:
                    continue
                params["sender_account_last_four"] = digits
                break
        if params["sender_account_last_four"]:
            break
    
    return params


def validate_transaction_params(params: Dict[str, Optional[str]]) -> tuple[bool, List[str]]:
    """
    Validate transaction parameters and return missing fields.
    
    Args:
        params: Dictionary with transaction parameters
        
    Returns:
        Tuple of (is_valid, missing_fields_list)
    """
    missing_fields = []
    
    # Check date
    if not params.get("date"):
        missing_fields.append("date (YYYY-MM-DD format)")
    else:
        try:
            datetime.strptime(params["date"], '%Y-%m-%d')
        except ValueError:
            missing_fields.append("date (invalid format, needs YYYY-MM-DD)")
    
    # Check time
    if not params.get("time"):
        missing_fields.append("time (HH:MM format)")
    else:
        try:
            datetime.strptime(params["time"], '%H:%M')
        except ValueError:
            missing_fields.append("time (invalid format, needs HH:MM)")
    
    # Check amount
    if not params.get("amount"):
        missing_fields.append("amount")
    else:
        try:
            amount = float(params["amount"])
            if amount <= 0:
                missing_fields.append("amount (must be positive)")
        except ValueError:
            missing_fields.append("amount (invalid number)")
    
    # Check last 4 digits
    if not params.get("sender_account_last_four"):
        missing_fields.append("sender account last 4 digits")
    else:
        last_four = params["sender_account_last_four"]
        if not last_four.isdigit() or len(last_four) != 4:
            missing_fields.append("sender account last 4 digits (must be exactly 4 digits)")
    
    is_valid = len(missing_fields) == 0
    return (is_valid, missing_fields)


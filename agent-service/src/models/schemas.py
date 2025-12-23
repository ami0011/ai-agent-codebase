from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any
from datetime import datetime


class ChatRequest(BaseModel):
    sessionId: Optional[str] = None
    message: str = Field(..., min_length=1, description="User message")


class StreamResponse(BaseModel):
    type: str = Field(..., description="Response type: router, agent_response, tool_call, error")
    content: str = Field(..., description="Response content")
    agent: Optional[str] = Field(None, description="Agent name if applicable")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class TransactionParams(BaseModel):
    date: Optional[str] = Field(None, description="Transaction date in YYYY-MM-DD format")
    time: Optional[str] = Field(None, description="Transaction time in HH:MM format")
    amount: Optional[float] = Field(None, description="Transaction amount")
    sender_account_last_four: Optional[str] = Field(None, description="Last 4 digits of sender account")
    
    @field_validator('date')
    @classmethod
    def validate_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('Date must be in YYYY-MM-DD format')
    
    @field_validator('time')
    @classmethod
    def validate_time(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        try:
            datetime.strptime(v, '%H:%M')
            return v
        except ValueError:
            raise ValueError('Time must be in HH:MM format')
    
    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError('Amount must be positive')
        return v
    
    @field_validator('sender_account_last_four')
    @classmethod
    def validate_last_four(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not v.isdigit() or len(v) != 4:
            raise ValueError('Sender account last four must be exactly 4 digits')
        return v


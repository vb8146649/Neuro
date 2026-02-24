"""Database models for AI conversations."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Individual chat message."""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Conversation(BaseModel):
    """Conversation document for MongoDB."""
    id: Optional[str] = Field(None, alias="_id")
    user_email: str
    title: str
    messages: list[ChatMessage] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class ChatRequest(BaseModel):
    """User chat request."""
    message: str
    conversation_id: Optional[str] = None
    temperature: float = 0.7


class ChatResponse(BaseModel):
    """AI chat response."""
    role: str = "assistant"
    content: str
    # conversation_id may be None when the database is unavailable
    conversation_id: Optional[str] = None
    timestamp: datetime

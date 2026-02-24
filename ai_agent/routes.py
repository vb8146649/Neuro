"""AI Agent API endpoints."""
import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

from ai_agent.models import ChatRequest, ChatResponse, Conversation
from ai_agent.agent import get_agent
from ai_agent.db import ConversationStore, get_db
from backend.api.users import get_user_email

logger = logging.getLogger("ai_agent.api")

router = APIRouter()


async def get_user_email_from_request(user_email: str = Depends(get_user_email)) -> str:
    """Extract and validate user email."""
    if not user_email:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user_email


@router.post("/chat")
async def chat(
    request: ChatRequest,
    user_email: str = Depends(get_user_email_from_request)
) -> ChatResponse:
    """
    Chat with AI agent.
    
    Creates a new conversation if conversation_id is not provided.
    """
    try:
        # Attempt to acquire DB, but permit operation even if unavailable
        try:
            db = get_db()
        except Exception as e:
            logger.warning(f"Database unavailable: {e}")
            db = None
        agent = get_agent()
        
        # Create or get conversation (non-blocking if db None)
        conversation = {"messages": []}
        conversation_id = None
        if db is not None and request.conversation_id:
            try:
                conversation = await ConversationStore.get_conversation(
                    request.conversation_id, user_email, db
                ) or {"messages": []}
                conversation_id = request.conversation_id
            except Exception as e:
                logger.warning(f"Error fetching conversation: {e}")
                conversation = {"messages": []}
        elif db is not None:
            try:
                conversation_id = await ConversationStore.create_conversation(
                    user_email,
                    f"Chat {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
                    db
                )
            except Exception as e:
                logger.warning(f"Error creating conversation: {e}")
                conversation_id = None
        
        # Get conversation history for context
        history = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in conversation.get("messages", [])
        ]
        
        # Get AI response
        ai_response = await agent.chat(
            request.message,
            conversation_history=history,
            temperature=request.temperature
        )
        
        # Save user message (ignore failures)
        if db is not None and conversation_id:
            try:
                await ConversationStore.add_message(
                    conversation_id, user_email, "user", request.message, db
                )
            except Exception as e:
                logger.warning(f"Failed to save user message: {e}")
        
        # Save AI response
        if db is not None and conversation_id:
            try:
                await ConversationStore.add_message(
                    conversation_id, user_email, "assistant", ai_response, db
                )
            except Exception as e:
                logger.warning(f"Failed to save AI response: {e}")
        
        return ChatResponse(
            role="assistant",
            content=ai_response,
            conversation_id=conversation_id,
            timestamp=datetime.utcnow()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations")
async def get_conversations(
    user_email: str = Depends(get_user_email_from_request)
) -> dict:
    """Get all conversations for user."""
    try:
        db = get_db()
        conversations = await ConversationStore.get_user_conversations(user_email, db)
        
        # Convert ObjectIds to strings
        for conv in conversations:
            conv["_id"] = str(conv["_id"])
        
        return {"conversations": conversations}
    except Exception as e:
        logger.error(f"Error fetching conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    user_email: str = Depends(get_user_email_from_request)
) -> Conversation:
    """Get specific conversation."""
    try:
        db = get_db()
        conversation = await ConversationStore.get_conversation(
            conversation_id, user_email, db
        )
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        conversation["_id"] = str(conversation["_id"])
        return Conversation(**conversation)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user_email: str = Depends(get_user_email_from_request)
) -> dict:
    """Delete conversation."""
    try:
        db = get_db()
        success = await ConversationStore.delete_conversation(
            conversation_id, user_email, db
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {"deleted": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

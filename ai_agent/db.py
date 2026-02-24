"""MongoDB service for conversation management."""
import logging
from datetime import datetime
from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

logger = logging.getLogger("ai_agent.db")

# Global database reference
_db: Optional[AsyncIOMotorDatabase] = None


def get_db() -> AsyncIOMotorDatabase:
    """Get database instance."""
    if _db is None:
        raise RuntimeError("Database not initialized")
    return _db


def set_db(db: AsyncIOMotorDatabase):
    """Set database instance."""
    global _db
    _db = db


class ConversationStore:
    """MongoDB operations for conversations."""
    
    @staticmethod
    async def create_conversation(
        user_email: str,
        title: str,
        db: Optional[AsyncIOMotorDatabase] = None
    ) -> str:
        """Create new conversation."""
        db = db if db is not None else get_db()
        result = await db.conversations.insert_one({
            "user_email": user_email,
            "title": title,
            "messages": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        })
        return str(result.inserted_id)
    
    @staticmethod
    async def get_conversation(
        conversation_id: str,
        user_email: str,
        db: Optional[AsyncIOMotorDatabase] = None
    ) -> Optional[dict]:
        """Get conversation by ID."""
        db = db if db is not None else get_db()
        try:
            return await db.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_email": user_email
            })
        except Exception as e:
            logger.error(f"Error fetching conversation: {e}")
            return None
    
    @staticmethod
    async def add_message(
        conversation_id: str,
        user_email: str,
        role: str,
        content: str,
        db: Optional[AsyncIOMotorDatabase] = None
    ) -> bool:
        """Add message to conversation."""
        db = db if db is not None else get_db()
        try:
            result = await db.conversations.update_one(
                {
                    "_id": ObjectId(conversation_id),
                    "user_email": user_email
                },
                {
                    "$push": {
                        "messages": {
                            "role": role,
                            "content": content,
                            "timestamp": datetime.utcnow()
                        }
                    },
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error adding message: {e}")
            return False
    
    @staticmethod
    async def get_user_conversations(
        user_email: str,
        db: Optional[AsyncIOMotorDatabase] = None
    ) -> list[dict]:
        """Get all conversations for user."""
        db = db if db is not None else get_db()
        try:
            return await db.conversations.find({
                "user_email": user_email
            }).sort("updated_at", -1).to_list(length=50)
        except Exception as e:
            logger.error(f"Error fetching user conversations: {e}")
            return []
    
    @staticmethod
    async def delete_conversation(
        conversation_id: str,
        user_email: str,
        db: Optional[AsyncIOMotorDatabase] = None
    ) -> bool:
        """Delete conversation."""
        db = db if db is not None else get_db()
        try:
            result = await db.conversations.delete_one({
                "_id": ObjectId(conversation_id),
                "user_email": user_email
            })
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting conversation: {e}")
            return False

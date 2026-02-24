"""Text-based AI Agent for NeuroPosture coaching and health advice."""
import os
import json
from typing import Optional
from abc import ABC, abstractmethod
import logging

# Load environment variables from .env if present
from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger("ai_agent")


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def chat(self, messages: list[dict], temperature: float = 0.7) -> str:
        """Send messages to LLM and get response."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI ChatGPT provider."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=api_key)
        except ImportError:
            logger.error("OpenAI package not installed. Install with: pip install openai")
            self.client = None
    
    async def chat(self, messages: list[dict], temperature: float = 0.7) -> str:
        if not self.client:
            raise RuntimeError("OpenAI client not initialized")
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=1000,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise


class GoogleProvider(LLMProvider):
    """Google Gemini provider."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        # choose a current supported Gemini model
        self.model = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel(self.model)
        except ImportError:
            logger.error("Google generativeai package not installed. Install with: pip install google-generativeai")
            self.client = None
    
    async def chat(self, messages: list[dict], temperature: float = 0.7) -> str:
        if not self.client:
            raise RuntimeError("Google client not initialized")
        
        try:
            # Convert messages: only 'user' or 'model' allowed by Gemini
            # 'system' is mapped to 'model'.
            chat_history = []
            for msg in messages[:-1]:  # all but last will be treated as history
                role = msg.get("role")
                if role == "system":
                    role = "model"
                # fallback to user/model only
                if role not in ("user", "model"):
                    role = "user"
                content = msg.get("content")
                # ensure parts list format
                parts = content if isinstance(content, list) else [content]
                chat_history.append({"role": role, "parts": parts})
            # start chat with history
            chat = self.client.start_chat(history=chat_history)
            # last message is the current user query
            last = messages[-1]
            user_text = last.get("content")
            response = chat.send_message(
                user_text,
                generation_config={"temperature": temperature}
            )
            return response.text
        except Exception as e:
            logger.error(f"Google API error: {e}")
            raise


class TextAIAgent:
    """Main AI Agent for text-based conversations."""
    
    SYSTEM_PROMPT = """You are NeuroPosture AI, a professional wellness and posture coach. You provide:
1. Real-time posture and form correction advice
2. Injury prevention strategies
3. Exercise recommendations based on user's fitness level
4. Recovery tips and rehabilitation guidance
5. General health and wellness advice

Be concise, supportive, and practical. Always prioritize user safety. If asked about medical conditions, recommend consulting healthcare professionals.
Keep responses to 2-3 sentences for real-time coaching."""
    
    def __init__(self, provider: Optional[LLMProvider] = None):
        """Initialize agent with LLM provider."""
        self.provider = provider
        self._initialize_provider()
    
    def _initialize_provider(self):
        """Auto-initialize provider based on environment variables."""
        if self.provider:
            return
        
        # Try OpenAI first
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            logger.info("Initializing OpenAI provider")
            self.provider = OpenAIProvider(openai_key)
            return
        
        # Try Google Gemini
        google_key = os.getenv("GOOGLE_API_KEY")
        if google_key:
            logger.info("Initializing Google Gemini provider")
            self.provider = GoogleProvider(google_key)
            return
        
        # If we reach here, no primary LLM keys were found
        logger.warning("No LLM API keys found in environment")
        # log what keys are present for diagnosis
        logger.debug(f"OPENAI_KEY present: {bool(openai_key)}")
        logger.debug(f"GOOGLE_KEY present: {bool(google_key)}")
        logger.debug(f"LIVEKIT_URL: {bool(os.getenv('LIVEKIT_URL'))}")
        logger.debug(f"MURF_KEY: {bool(os.getenv('MURF_API_KEY'))}")
        logger.debug(f"DEEPGRAM_KEY: {bool(os.getenv('DEEPGRAM_API_KEY'))}")
    
    async def chat(
        self, 
        user_message: str,
        conversation_history: Optional[list[dict]] = None,
        temperature: float = 0.7
    ) -> str:
        """Process user message and return AI response."""
        
        if not self.provider:
            raise RuntimeError("No LLM provider configured")
        
        messages = []
        
        # Add system prompt
        messages.append({
            "role": "system",
            "content": self.SYSTEM_PROMPT
        })
        
        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history)
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            response = await self.provider.chat(messages, temperature=temperature)
            return response
        except Exception as e:
            logger.error(f"Chat error: {e}")
            raise


# Singleton instance
_agent_instance: Optional[TextAIAgent] = None


def get_agent() -> TextAIAgent:
    """Get or create singleton agent instance."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = TextAIAgent()
    return _agent_instance


def set_agent(agent: TextAIAgent):
    """Set custom agent instance (useful for testing)."""
    global _agent_instance
    _agent_instance = agent

// API functions for AI agent chat
import { fetchApiWithAuth, postApi } from './api'

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}

export interface Conversation {
  _id: string
  user_email: string
  title: string
  messages: ChatMessage[]
  created_at: string
  updated_at: string
}

export async function sendMessage(
  message: string,
  conversationId?: string,
  temperature: number = 0.7
): Promise<{ content: string; conversation_id: string; timestamp: string }> {
  const response = await fetchApiWithAuth<any>('/agent/chat', {
    method: 'POST',
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      temperature,
    }),
  })
  return {
    content: response.content,
    conversation_id: response.conversation_id,
    timestamp: response.timestamp,
  }
}

export async function getConversations(): Promise<Conversation[]> {
  const response = await fetchApiWithAuth<{ conversations: any[] }>('/agent/conversations')
  return response.conversations.map((conv: any) => ({
    ...conv,
    _id: conv._id,
  }))
}

export async function getConversation(conversationId: string): Promise<Conversation> {
  return fetchApiWithAuth<Conversation>(`/agent/conversations/${conversationId}`)
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await fetchApiWithAuth(`/agent/conversations/${conversationId}`, { method: 'DELETE' })
}

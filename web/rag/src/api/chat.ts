import axios from 'axios'
import type { TChatMessage } from '@gravity-ui/aikit'

export type ChatTurn = {
  role: 'user' | 'assistant'
  content: string
}

const api = axios.create({
  baseURL: '/api',
  timeout: 180000,
})

// sendChat отправляет историю и возвращает ответ бота в markdown.
export async function sendChat(messages: ChatTurn[], signal?: AbortSignal): Promise<string> {
  const response = await api.post<{ content: string }>('/chat', { messages }, { signal })
  if (!response.data.content) {
    throw new Error('empty chat response')
  }
  return response.data.content
}

// isChatCanceled отличает отмену запроса от сбоя сервиса.
export function isChatCanceled(error: unknown) {
  return axios.isCancel(error)
}

// chatTurns оставляет только текстовые реплики пользователя и ассистента.
export function chatTurns(messages: TChatMessage[]): ChatTurn[] {
  return messages.flatMap((message) => {
    if ((message.role !== 'user' && message.role !== 'assistant') || typeof message.content !== 'string') {
      return []
    }
    return [{ role: message.role, content: message.content }]
  })
}

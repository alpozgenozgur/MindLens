import type { Language, Profile } from './content'

export type RequestData = {
  request_id: string
  message: string
  psychologist: Profile
  language?: Language
  reset_language?: boolean
  compare?: Profile[]
}

export type Reply = {
  psychologist: Profile | null
  text: string
  passages: { chunk_id: string; title: string; section: 'theory' | 'evidence' | 'practice';
    sources: { id: string; title: string; url: string }[] }[]
  notice?: 'local_lookup' | 'provider_missing' | 'retrieval_unavailable'
}

export type ChatResult = {
  session_id: string
  language: Language
  preference: Language | null
  replies: Reply[]
  comparison: string | null
}

export type Status = { provider_configured: boolean }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, { cache: 'no-store', ...init })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new ApiError(response.status, typeof payload?.detail === 'string' ? payload.detail : '')
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

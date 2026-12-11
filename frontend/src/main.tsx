import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import Markdown from 'react-markdown'
import { ApiError, api, type ChatResult, type Reply, type RequestData, type Status } from './api'
import { copy, names, profiles, type Language, type Profile } from './content'
import './styles.css'

type Turn = { request: RequestData; result?: ChatResult }

function LensMark({ profile }: { profile: Profile }) {
  return <span className={`lens-mark ${profile}`} aria-hidden="true"><i /><i /><i /></span>
}

function Answer({ reply, lang }: { reply: Reply; lang: Language }) {
  const t = copy[lang]
  const isExcerpt = reply.notice === 'local_lookup'
  return (
    <article className={`answer ${reply.psychologist ?? 'safety'}`}>
      <header>
        {reply.psychologist && <LensMark profile={reply.psychologist} />}
        <span>{reply.psychologist ? names[reply.psychologist] : t.safety}</span>
        {isExcerpt && <span className="annotation">{t.localExcerpt}</span>}
      </header>
      <div className="reply-body" lang={isExcerpt ? 'en' : lang}>
        <Markdown skipHtml disallowedElements={['img']} components={{ a: ({ children }) => <>{children}</> }}>
          {reply.text}
        </Markdown>
      </div>
      {reply.notice === 'retrieval_unavailable' && <p className="annotation">{t.retrievalUnavailable}</p>}
      {reply.passages.length > 0 && (
        <details className="sources">
          <summary>{t.sources}</summary>
          {reply.passages.map(p => (
            <div key={p.chunk_id} className="passage">
              <h4><span lang="en">{p.title}</span> <span>· {t.section[p.section]}</span></h4>
              <ul>{p.sources.map(s => (
                <li key={s.id}><a href={s.url} target="_blank" rel="noreferrer" lang="en">{s.title}</a></li>
              ))}</ul>
            </div>
          ))}
        </details>
      )}
    </article>
  )
}

function App() {
  const [status, setStatus] = useState<Status | null | undefined>()
  const [profile, setProfile] = useState<Profile>('freud')
  const [compare, setCompare] = useState(false)
  const [selected, setSelected] = useState<Profile[]>(profiles)
  const [language, setLanguage] = useState<Language | 'auto'>('auto')
  const [detected, setDetected] = useState<Language>('en')
  const [turns, setTurns] = useState<Turn[]>([])
  const [draft, setDraft] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<{ message: string; retry?: RequestData }>()
  const [clearing, setClearing] = useState(false)
  const session = useRef<string | undefined>(undefined)
  const active = useRef<AbortController | undefined>(undefined)
  const resetLanguage = useRef(false)
  const feed = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const lang = language === 'auto' ? detected : language
  const t = copy[lang]

  function checkStatus() {
    api<Status>('/status').then(setStatus).catch(() => setStatus(null))
  }

  useEffect(checkStatus, [])
  useEffect(() => { document.documentElement.lang = lang }, [lang])
  useEffect(() => {
    const panel = feed.current
    if (panel && turns.length) panel.scrollTop = panel.scrollHeight
  }, [turns, pending])

  async function send(request: RequestData, retry = false) {
    if (active.current) return
    const controller = new AbortController()
    active.current = controller
    setPending(true)
    setError(undefined)
    if (!retry) {
      setDraft('')
      setTurns(previous => [...previous, { request }])
    }
    try {
      if (!session.current) {
        const result = await api<{ session_id: string }>('/sessions', { method: 'POST', signal: controller.signal })
        session.current = result.session_id
      }
      const result = await api<ChatResult>('/chat', {
        method: 'POST', signal: controller.signal, headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...request, session_id: session.current }),
      })
      if (controller.signal.aborted) return
      resetLanguage.current = false
      setLanguage(result.preference ?? 'auto')
      setDetected(result.language)
      setTurns(previous => previous.map(turn => turn.request.request_id === request.request_id
        ? { ...turn, result } : turn))
      if (!status) checkStatus()
    } catch (err) {
      if (!controller.signal.aborted) {
        setError({
          message: err instanceof ApiError && err.status === 404 ? t.expired
            : err instanceof ApiError && err.message ? err.message : t.networkError,
          retry: err instanceof ApiError && err.status === 404 ? undefined : request,
        })
      }
    } finally {
      if (active.current === controller) {
        active.current = undefined
        setPending(false)
      }
    }
  }

  async function clear() {
    if (clearing) return
    setClearing(true)
    active.current?.abort()
    active.current = undefined
    setPending(false)
    try {
      if (session.current) await api(`/sessions/${session.current}`, { method: 'DELETE' })
      session.current = undefined
      setTurns([])
      setDraft('')
      setError(undefined)
      input.current?.focus()
    } catch {
      setError({ message: t.networkError })
    } finally {
      setClearing(false)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!draft.trim() || pending || clearing || (compare && selected.length < 2)) return
    void send({
      request_id: crypto.randomUUID(), message: draft.trim(), psychologist: profile,
      language: language === 'auto' ? undefined : language,
      reset_language: resetLanguage.current || undefined,
      compare: compare ? selected : undefined,
    })
  }

  const lastMessage = [...turns].reverse().find(turn => turn.result)?.request.message
  return (
    <>
      <header className="site-header">
        <div className="site-bar">
          <div className="brand"><span className="brand-mark" aria-hidden="true" />MindLens</div>
          <div className="header-controls">
            {status !== undefined && <span className={`status ${status ? 'ready' : 'unavailable'}`} role="status">
              {status ? status.provider_configured ? t.online : t.offline : t.unavailable}
            </span>}
            <label className="language-control">
              <span>{t.language}</span>
              <select value={language} disabled={pending} aria-label={t.language} onChange={event => {
                resetLanguage.current = event.target.value === 'auto'
                setLanguage(event.target.value as Language | 'auto')
              }}>
                <option value="auto">{t.auto}</option><option value="en">English</option><option value="tr">Türkçe</option>
              </select>
            </label>
          </div>
        </div>
      </header>
      <main className="workspace">
        <aside className="sidebar" aria-label={t.lenses}>
          <h2>{compare ? t.selectCompare : t.lenses}</h2>
          <div className="profile-grid">
            {profiles.map(id => {
              const isSelected = compare ? selected.includes(id) : id === profile
              return (
                <button key={id} type="button" className={`profile-card ${id}`} aria-pressed={isSelected} onClick={() => {
                  if (!compare) setProfile(id)
                  else setSelected(previous => previous.includes(id) ? previous.filter(item => item !== id) : [...previous, id])
                }}>
                  <LensMark profile={id} />
                  <span><strong>{names[id]}</strong><small>{t.descriptors[id]}</small></span>
                </button>
              )
            })}
          </div>
          <button className="compare-button" type="button" aria-pressed={compare} onClick={() => setCompare(!compare)}>
            <span aria-hidden="true">⇄</span>{compare ? t.stopCompare : t.compare}
          </button>
        </aside>
        <section className="conversation" aria-label={compare ? t.compare : names[profile]}>
          <div className="conversation-bar">
            <span>{compare ? t.compare : names[profile]}</span>
            <button className="clear-button" type="button" onClick={() => void clear()}
              disabled={clearing || (!turns.length && !draft && !error)}>{t.clear}</button>
          </div>
          <div ref={feed} className={turns.length ? 'feed has-turns' : 'feed'} role="log" aria-live="polite">
            {!turns.length && (
              <div className="welcome">
                <div className="welcome-rule" aria-hidden="true" />
                <h1>{t.title}</h1>
                <p>{t.intro}</p>
                <div className="examples">
                  {t.examples[profile].map(example => (
                    <button key={example} type="button" onClick={() => { setDraft(example); input.current?.focus() }}>
                      <span>{example}</span><span aria-hidden="true">↗</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
            {turns.map(turn => (
              <div className="turn" key={turn.request.request_id}>
                <p className="user-message">{turn.request.message}</p>
                {turn.result && <div className={`answers ${turn.result.replies.length > 1 ? 'multiple' : ''}`}>
                  {turn.result.replies.map(reply => (
                    <Answer key={reply.psychologist ?? 'safety'} reply={reply} lang={turn.result!.language} />
                  ))}
                  {turn.result.comparison && <div className="comparison" lang={turn.result.language}>
                    <h3>{copy[turn.result.language].comparison}</h3><p>{turn.result.comparison}</p>
                  </div>}
                </div>}
              </div>
            ))}
            {pending && <p className="loading" role="status"><span />{t.loading}</p>}
          </div>
          <form className="composer" onSubmit={submit}>
            {error && <div className="error" role="alert">
              <span>{error.message}</span>
              {error.retry && <button type="button" onClick={() => void send(error.retry!, true)}>{t.retry}</button>}
            </div>}
            {compare && lastMessage && <button className="use-last" type="button" onClick={() => {
              setDraft(lastMessage); input.current?.focus()
            }}>{t.lastScenario}</button>}
            <div className="input-row">
              <textarea ref={input} aria-label={t.message} value={draft} maxLength={4000} rows={2}
                onChange={event => setDraft(event.target.value)} placeholder={compare ? t.comparePlaceholder : t.placeholder}
                onKeyDown={event => {
                  if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault()
                    event.currentTarget.form?.requestSubmit()
                  }
                }} />
              <button className="send-button" type="submit" disabled={!draft.trim() || pending || clearing || (compare && selected.length < 2)}>
                {t.send}<span aria-hidden="true">↑</span>
              </button>
            </div>
            {status && !status.provider_configured && <p className="setup-note">{t.offlineHelp}</p>}
          </form>
        </section>
      </main>
      <footer className="site-footer">
        <p>{t.disclosure}</p>
        <p>{status && !status.provider_configured ? t.localPrivacy : t.privacy}</p>
      </footer>
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)

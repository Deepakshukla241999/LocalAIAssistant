import { useState, useEffect, useRef } from 'react'
import appBackground from './assets/app-background.png'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

const DOMAIN_OPTIONS = [
  { value: 'research', label: 'Research', title: 'Research Assistant AI', memoryTitle: 'Brain (Learned Facts)', documentTitle: 'Document Library' },
  { value: 'healthcare', label: 'Healthcare', title: 'Healthcare Assistant', memoryTitle: 'Clinical Memory', documentTitle: 'Medical Documents' },
  { value: 'legal', label: 'Legal', title: 'Legal Assistant', memoryTitle: 'Legal Memory', documentTitle: 'Legal Documents' },
  { value: 'finance', label: 'Finance', title: 'Finance Assistant', memoryTitle: 'Finance Memory', documentTitle: 'Finance Documents' },
  { value: 'support', label: 'Support', title: 'Support Assistant', memoryTitle: 'Support Memory', documentTitle: 'Support Docs' },
  { value: 'custom', label: 'Custom', title: 'Custom Domain Assistant', memoryTitle: 'Domain Memory', documentTitle: 'Custom Documents' },
]

const THEME_OPTIONS = [
  {
    value: 'dark',
    label: 'Dark Premium',
    palette: {
      background: '#0a0e1a',
      backgroundAlt: '#121a2d',
      panel: 'rgba(15, 23, 42, 0.72)',
      panelSoft: 'rgba(17, 27, 42, 0.76)',
      text: '#edf6ff',
      muted: '#b8c7dd',
      border: 'rgba(148, 163, 184, 0.24)',
      accent: '#67e8f9',
      accentStrong: '#60a5fa',
      accentSoft: 'rgba(103, 232, 249, 0.12)',
      userBubble: '#1d4ed8',
      aiBubble: 'rgba(15, 23, 42, 0.72)',
      input: 'rgba(9, 14, 25, 0.9)',
      sidebar: 'rgba(10, 14, 26, 0.78)',
      success: '#34d399',
      danger: '#f87171',
    },
  },
  {
    value: 'glass',
    label: 'Glassmorphism',
    palette: {
      background: '#0f172a',
      backgroundAlt: '#111827',
      panel: 'rgba(15, 23, 42, 0.6)',
      panelSoft: 'rgba(30, 41, 59, 0.6)',
      text: '#e2e8f0',
      muted: '#cbd5e1',
      border: 'rgba(148, 163, 184, 0.28)',
      accent: '#8b5cf6',
      accentStrong: '#38bdf8',
      accentSoft: 'rgba(139, 92, 246, 0.18)',
      userBubble: '#8b5cf6',
      aiBubble: 'rgba(30, 41, 59, 0.7)',
      input: 'rgba(15, 23, 42, 0.5)',
      sidebar: 'rgba(15, 23, 42, 0.55)',
      success: '#22c55e',
      danger: '#f87171',
    },
  },
  {
    value: 'light',
    label: 'Minimal Light',
    palette: {
      background: '#f5f7fb',
      backgroundAlt: '#edf2f7',
      panel: '#ffffff',
      panelSoft: '#f8fafc',
      text: '#0f172a',
      muted: '#5b6473',
      border: '#dfe7f2',
      accent: '#2563eb',
      accentStrong: '#0ea5e9',
      accentSoft: '#e0f2fe',
      userBubble: '#2563eb',
      aiBubble: '#eef2ff',
      input: '#ffffff',
      sidebar: '#f8fafc',
      success: '#16a34a',
      danger: '#dc2626',
    },
  },
  {
    value: 'futuristic',
    label: 'Futuristic AI',
    palette: {
      background: '#050816',
      backgroundAlt: '#0b1120',
      panel: '#0d1528',
      panelSoft: '#111d36',
      text: '#dfeaff',
      muted: '#9ac1ff',
      border: 'rgba(96, 165, 250, 0.35)',
      accent: '#22d3ee',
      accentStrong: '#60a5fa',
      accentSoft: 'rgba(34, 211, 238, 0.14)',
      userBubble: '#0ea5e9',
      aiBubble: '#11213b',
      input: '#09111d',
      sidebar: '#07101a',
      success: '#4ade80',
      danger: '#fb7185',
    },
  },
]

function getInitialTheme() {
  if (typeof window === 'undefined') return 'dark'
  const saved = window.localStorage.getItem('localai-theme')
  return THEME_OPTIONS.some((option) => option.value === saved) ? saved : 'dark'
}

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [mode, setMode] = useState('standard')
  const [domain, setDomain] = useState('research')
  const [theme, setTheme] = useState(getInitialTheme)
  const [isLoading, setIsLoading] = useState(false)

  const [uploadStatus, setUploadStatus] = useState('')

  const [memories, setMemories] = useState([])
  const [documents, setDocuments] = useState([])

  const fileInputRef = useRef(null)

  const selectedDomain = DOMAIN_OPTIONS.find((entry) => entry.value === domain) || DOMAIN_OPTIONS[0]
  const activeTheme = THEME_OPTIONS.find((entry) => entry.value === theme) || THEME_OPTIONS[0]
  const palette = activeTheme.palette

  useEffect(() => {
    window.localStorage.setItem('localai-theme', theme)
  }, [theme])

  const fetchMemories = async (selectedDomainName = domain) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/memory?domain=${encodeURIComponent(selectedDomainName)}`)
      const data = await response.json()
      if (data.memories) setMemories(data.memories)
    } catch (error) {
      console.error('Failed to fetch memories:', error)
    }
  }

  const fetchDocuments = async (selectedDomainName = domain) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/documents?domain=${encodeURIComponent(selectedDomainName)}`)
      const data = await response.json()
      if (data.documents) setDocuments(data.documents)
    } catch (error) {
      console.error('Failed to fetch documents:', error)
    }
  }

  const fetchChatHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/chat/history`)
      const data = await response.json()
      if (data.messages) setMessages(data.messages)
    } catch (error) {
      console.error('Failed to fetch chat history:', error)
    }
  }

  useEffect(() => {
    void fetchMemories(domain)
    void fetchDocuments(domain)
  }, [domain])

  useEffect(() => {
    void fetchChatHistory()
  }, [])

  const handleDeleteMemory = async (id) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/memory/${id}`, {
        method: 'DELETE',
      })
      const data = await response.json()
      if (!data.error) await fetchMemories(domain)
    } catch (error) {
      console.error('Failed to delete memory:', error)
    }
  }

  const handleDeleteDocument = async (title) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/documents?domain=${encodeURIComponent(domain)}&title=${encodeURIComponent(title)}`, {
        method: 'DELETE',
      })
      const data = await response.json()
      if (!data.error) await fetchDocuments(domain)
    } catch (error) {
      console.error('Failed to delete document:', error)
    }
  }

  const sendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim()) return

    const userMessage = { role: 'user', content: input }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: input, mode: mode, domain: domain }),
      })

      const data = await response.json()

      const aiMessage = {
        role: 'ai',
        content: data.reply,
        sources: data.sources,
      }

      setMessages((prev) => [...prev, aiMessage])

      if (mode === 'standard') await fetchMemories(domain)
    } catch (error) {
      console.error('Error:', error)
      setMessages((prev) => [...prev, { role: 'ai', content: 'Error connecting to backend.' }])
    } finally {
      setIsLoading(false)
    }
  }

  const handleFileUpload = async (fileToUpload) => {
    if (!fileToUpload) return

    setUploadStatus('Processing PDF...')
    const formData = new FormData()
    formData.append('file', fileToUpload)
    formData.append('domain', domain)

    try {
      const response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: formData,
      })
      const data = await response.json()
      if (data.error) {
        setUploadStatus(`Error: ${data.error}`)
      } else {
        setUploadStatus(`Success: ${data.message}`)
        await fetchDocuments()
      }
    } catch {
      setUploadStatus('Upload failed.')
    }
  }

  const triggerFilePicker = () => {
    fileInputRef.current?.click()
  }

  const onFileSelected = (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    void handleFileUpload(file)
  }

  const formInputStyle = {
    flexGrow: 1,
    padding: '12px 14px',
    borderRadius: '14px',
    border: `1px solid ${palette.border}`,
    background: palette.input,
    color: palette.text,
    outline: 'none',
    boxShadow: 'inset 0 1px 2px rgba(15, 23, 42, 0.2)',
  }

  const panelStyle = {
    background: `linear-gradient(180deg, ${palette.panel} 0%, ${palette.panelSoft} 100%)`,
    border: `1px solid ${palette.border}`,
    borderRadius: '22px',
    boxShadow: `0 0 0 1px rgba(148, 163, 184, 0.08), 0 18px 42px rgba(15, 23, 42, 0.28), 0 0 30px ${palette.accentSoft}`,
    backdropFilter: 'blur(14px)',
    WebkitBackdropFilter: 'blur(14px)',
  }

  return (
    <div
      style={{
        position: 'relative',
        minHeight: '100vh',
        backgroundImage: `radial-gradient(circle at top left, rgba(103, 232, 249, 0.18), transparent 25%), radial-gradient(circle at bottom right, rgba(96, 165, 250, 0.18), transparent 28%), linear-gradient(135deg, rgba(10, 14, 26, 0.76) 0%, rgba(18, 26, 45, 0.72) 100%), url(${appBackground})`,
        backgroundSize: 'cover',
        backgroundPosition: 'center center',
        backgroundAttachment: 'fixed',
        color: palette.text,
        padding: '24px',
        fontFamily: 'Inter, Segoe UI, sans-serif',
        transition: 'all 0.25s ease',
        overflow: 'hidden',
      }}
    >
      <div style={{ position: 'absolute', inset: '0', background: 'linear-gradient(120deg, rgba(11, 16, 32, 0.08), rgba(148, 163, 184, 0.04))', pointerEvents: 'none' }} />
      <div style={{ position: 'relative', maxWidth: '1280px', margin: '0 auto', display: 'flex', gap: '20px', alignItems: 'flex-start' }}>
        <div style={{ flex: '2.2', minWidth: '0' }}>
          <header
            style={{
              ...panelStyle,
              position: 'relative',
              overflow: 'hidden',
              padding: '18px 20px',
              marginBottom: '20px',
              background: `linear-gradient(135deg, rgba(15, 23, 42, 0.84) 0%, rgba(17, 27, 42, 0.92) 100%)`,
            }}
          >
            <div style={{ position: 'absolute', inset: '0 auto auto 0', width: '200px', height: '200px', background: `radial-gradient(circle, ${palette.accentSoft} 0%, transparent 70%)`, filter: 'blur(18px)' }} />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
              <div style={{ position: 'relative', zIndex: 1 }}>
                <div style={{ fontSize: '12px', letterSpacing: '0.12em', textTransform: 'uppercase', color: palette.muted, marginBottom: '8px' }}>
                  AI workspace
                </div>
                <h2 style={{ margin: 0, fontSize: '2rem', fontWeight: 700, letterSpacing: '-0.04em' }}>{selectedDomain.title}</h2>
              </div>

              <div style={{ position: 'relative', zIndex: 1, display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                {THEME_OPTIONS.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setTheme(option.value)}
                    style={{
                      border: theme === option.value ? `1px solid ${palette.accent}` : `1px solid ${palette.border}`,
                      background: theme === option.value ? `linear-gradient(135deg, ${palette.accentSoft}, ${palette.input})` : palette.input,
                      color: palette.text,
                      borderRadius: '999px',
                      padding: '8px 12px',
                      cursor: 'pointer',
                      fontSize: '12px',
                      fontWeight: 700,
                      letterSpacing: '0.02em',
                      transition: 'all 0.2s ease',
                      boxShadow: theme === option.value ? `0 0 0 1px ${palette.accent}, 0 0 18px ${palette.accentSoft}` : 'none',
                    }}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ position: 'relative', zIndex: 1, display: 'flex', gap: '18px', flexWrap: 'wrap', alignItems: 'center', marginTop: '18px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px', color: palette.muted }}>
                <span style={{ fontWeight: 600, color: palette.text }}>Domain</span>
                <select
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  style={{
                    padding: '8px 12px',
                    borderRadius: '10px',
                    border: `1px solid ${palette.border}`,
                    background: palette.input,
                    color: palette.text,
                    outline: 'none',
                    boxShadow: 'inset 0 1px 2px rgba(15, 23, 42, 0.18)',
                  }}
                >
                  {DOMAIN_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>

              <label style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px', color: palette.text, background: palette.accentSoft, border: `1px solid ${palette.border}`, borderRadius: '999px', padding: '8px 12px' }}>
                <input type="radio" value="standard" checked={mode === 'standard'} onChange={() => setMode('standard')} />
                Standard Memory
              </label>
              <label style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px', color: palette.text, background: palette.accentSoft, border: `1px solid ${palette.border}`, borderRadius: '999px', padding: '8px 12px' }}>
                <input type="radio" value="paper" checked={mode === 'paper'} onChange={() => setMode('paper')} />
                Paper RAG
              </label>
            </div>
          </header>

          <div
            style={{
              ...panelStyle,
              height: '46vh',
              overflowY: 'auto',
              padding: '18px',
              marginBottom: '20px',
              background: `linear-gradient(180deg, rgba(17, 27, 42, 0.76) 0%, rgba(15, 23, 42, 0.88) 100%)`,
            }}
          >
            {messages.length === 0 ? (
              <p style={{ color: palette.muted, textAlign: 'center', marginTop: '18px' }}>Start chatting...</p>
            ) : (
              messages.map((msg, idx) => (
                <div key={`${msg.role}-${idx}`} style={{ margin: '12px 0', textAlign: msg.role === 'user' ? 'right' : 'left' }}>
                  <div
                    style={{
                      display: 'inline-block',
                      padding: '12px 16px',
                      borderRadius: '18px',
                      background: msg.role === 'user' ? `linear-gradient(135deg, ${palette.userBubble} 0%, ${palette.accentStrong} 100%)` : `linear-gradient(180deg, ${palette.aiBubble} 0%, rgba(15, 23, 42, 0.94) 100%)`,
                      color: palette.text,
                      maxWidth: '80%',
                      textAlign: 'left',
                      fontSize: '14px',
                      border: `1px solid ${palette.border}`,
                      boxShadow: msg.role === 'user' ? `0 14px 30px rgba(59, 130, 246, 0.2)` : '0 10px 20px rgba(15, 23, 42, 0.12)',
                    }}
                  >
                    <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{msg.content}</div>

                    {msg.sources && msg.sources.length > 0 && (
                      <div style={{ marginTop: '12px', borderTop: `1px solid ${palette.border}`, paddingTop: '8px' }}>
                        <details>
                          <summary style={{ fontSize: '12px', fontWeight: 'bold', cursor: 'pointer', color: palette.muted }}>
                            View Sources ({msg.sources.length})
                          </summary>
                          <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {msg.sources.map((src, i) => (
                              <div
                                key={i}
                                style={{
                                  background: palette.input,
                                  padding: '8px 10px',
                                  borderRadius: '10px',
                                  border: `1px solid ${palette.border}`,
                                  fontSize: '12px',
                                }}
                              >
                                <strong style={{ color: palette.accentStrong }}>📄 {src.title}</strong>
                                <span style={{ color: palette.muted, marginLeft: '5px' }}>(Match: {(src.score * 100).toFixed(1)}%)</span>
                                <p style={{ marginTop: '4px', color: palette.text, fontStyle: 'italic' }}>
                                  "{src.text}"
                                </p>
                              </div>
                            ))}
                          </div>
                        </details>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            {isLoading && <p style={{ color: palette.muted, fontStyle: 'italic', marginTop: '10px' }}>Thinking...</p>}
          </div>

          <form onSubmit={sendMessage} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
            <input
              type="file"
              ref={fileInputRef}
              accept="application/pdf"
              onChange={onFileSelected}
              style={{ display: 'none' }}
            />

            <button
              type="button"
              aria-label="Add research paper"
              onClick={triggerFilePicker}
              style={{
                width: '48px',
                height: '48px',
                borderRadius: '16px',
                border: `1px solid ${palette.border}`,
                background: `linear-gradient(135deg, ${palette.accentSoft} 0%, ${palette.input} 100%)`,
                color: palette.text,
                fontSize: '30px',
                fontWeight: 700,
                lineHeight: 1,
                cursor: 'pointer',
                boxShadow: `0 10px 26px rgba(15, 23, 42, 0.2), 0 0 20px ${palette.accentSoft}`,
                transition: 'transform 0.2s ease, box-shadow 0.2s ease',
              }}
            >
              +
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={`Type in ${mode} mode...`}
              style={{
                ...formInputStyle,
                boxShadow: `inset 0 1px 2px rgba(15, 23, 42, 0.2), 0 0 0 1px rgba(148,163,184,0.08)`,
              }}
            />
            <button
              type="submit"
              disabled={isLoading}
              style={{
                padding: '12px 24px',
                background: `linear-gradient(135deg, ${palette.accentStrong}, ${palette.accent})`,
                color: '#06131a',
                border: 'none',
                borderRadius: '14px',
                cursor: isLoading ? 'not-allowed' : 'pointer',
                fontWeight: 800,
                letterSpacing: '0.02em',
                opacity: isLoading ? 0.75 : 1,
                boxShadow: `0 12px 24px ${palette.accentSoft}`,
              }}
            >
              Send
            </button>
          </form>
          {uploadStatus && (
            <p style={{ fontSize: '13px', marginTop: '12px', color: uploadStatus.includes('Error') ? palette.danger : palette.success }}>
              {uploadStatus}
            </p>
          )}
        </div>

        <aside
          style={{
            flex: '1',
            minWidth: '320px',
            background: `linear-gradient(180deg, rgba(10, 14, 26, 0.82) 0%, rgba(17, 27, 42, 0.88) 100%)`,
            border: `1px solid ${palette.border}`,
            borderRadius: '22px',
            padding: '20px',
            height: '85vh',
            overflowY: 'auto',
            boxShadow: `0 15px 35px rgba(15, 23, 42, 0.2), 0 0 24px ${palette.accentSoft}`,
            backdropFilter: 'blur(14px)',
            WebkitBackdropFilter: 'blur(14px)',
          }}
        >
          <h3 style={{ borderBottom: `2px solid ${palette.accent}`, paddingBottom: '10px', marginBottom: '15px', fontSize: '1.3rem' }}>
            {selectedDomain.memoryTitle}
          </h3>
          {memories.length === 0 ? (
            <p style={{ color: palette.muted, fontSize: '14px' }}>
              No memories stored for this {selectedDomain.label.toLowerCase()} domain yet.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {memories.map((mem) => (
                <div
                  key={mem.id}
                  style={{
                    background: `linear-gradient(180deg, ${palette.panel} 0%, ${palette.panelSoft} 100%)`,
                    padding: '12px',
                    borderRadius: '14px',
                    border: `1px solid ${palette.border}`,
                    boxShadow: `0 8px 18px rgba(15, 23, 42, 0.12), 0 0 14px ${palette.accentSoft}`,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span
                      style={{
                        fontSize: '11px',
                        fontWeight: 'bold',
                        textTransform: 'uppercase',
                        color: palette.accentStrong,
                        background: palette.accentSoft,
                        padding: '4px 8px',
                        borderRadius: '999px',
                      }}
                    >
                      {mem.category}
                    </span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span
                        style={{
                          fontSize: '10px',
                          fontWeight: 'bold',
                          color: palette.text,
                          background: palette.panelSoft,
                          padding: '3px 7px',
                          borderRadius: '999px',
                          textTransform: 'capitalize',
                        }}
                      >
                        {mem.domain || 'research'}
                      </span>
                      <button
                        onClick={() => handleDeleteMemory(mem.id)}
                        style={{ background: 'none', border: 'none', color: palette.danger, cursor: 'pointer', fontSize: '16px', padding: '0 4px' }}
                        title="Delete Memory"
                      >
                        ×
                      </button>
                    </div>
                  </div>
                  <p style={{ fontSize: '14px', margin: 0, color: palette.text, lineHeight: 1.5 }}>{mem.fact}</p>
                </div>
              ))}
            </div>
          )}

          <div style={{ marginTop: '30px' }}>
            <h3 style={{ borderBottom: `2px solid ${palette.accentStrong}`, paddingBottom: '10px', marginBottom: '15px' }}>
              {selectedDomain.documentTitle}
            </h3>
            {documents.length === 0 ? (
              <p style={{ color: palette.muted, fontSize: '14px' }}>
                No papers uploaded for this {selectedDomain.label.toLowerCase()} domain yet.
              </p>
            ) : (
              <ul style={{ listStyleType: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {documents.map((doc, idx) => (
                  <li
                    key={`${doc.title}-${idx}`}
                    style={{
                      background: palette.panelSoft,
                      padding: '10px 12px',
                      borderRadius: '12px',
                      fontSize: '13px',
                      color: palette.text,
                      wordBreak: 'break-word',
                      border: `1px solid ${palette.border}`,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: '8px',
                    }}
                  >
                    <span style={{ fontWeight: 'bold', flexGrow: 1 }}>{doc.title}</span>
                    <span style={{ color: palette.muted, fontSize: '12px', whiteSpace: 'nowrap' }}>{doc.chunk_count} chunks</span>
                    <button
                      type="button"
                      onClick={() => handleDeleteDocument(doc.title)}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: palette.danger,
                        cursor: 'pointer',
                        fontSize: '18px',
                        lineHeight: 1,
                        padding: 0,
                      }}
                      aria-label={`Delete ${doc.title}`}
                      title="Delete document"
                    >
                      ×
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}

export default App

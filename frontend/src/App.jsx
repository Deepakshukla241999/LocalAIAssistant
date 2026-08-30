import { useState, useEffect } from 'react'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

const DOMAIN_OPTIONS = [
  { value: 'research', label: 'Research', title: 'Research Assistant AI', memoryTitle: 'Brain (Learned Facts)', documentTitle: 'Document Library' },
  { value: 'healthcare', label: 'Healthcare', title: 'Healthcare Assistant', memoryTitle: 'Clinical Memory', documentTitle: 'Medical Documents' },
  { value: 'legal', label: 'Legal', title: 'Legal Assistant', memoryTitle: 'Legal Memory', documentTitle: 'Legal Documents' },
  { value: 'finance', label: 'Finance', title: 'Finance Assistant', memoryTitle: 'Finance Memory', documentTitle: 'Finance Documents' },
  { value: 'support', label: 'Support', title: 'Support Assistant', memoryTitle: 'Support Memory', documentTitle: 'Support Docs' },
  { value: 'custom', label: 'Custom', title: 'Custom Domain Assistant', memoryTitle: 'Domain Memory', documentTitle: 'Custom Documents' },
];

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [mode, setMode] = useState('standard');
  const [domain, setDomain] = useState('research');
  const [isLoading, setIsLoading] = useState(false);

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState('');

  const [memories, setMemories] = useState([]);
  const [documents, setDocuments] = useState([]);
  const selectedDomain = DOMAIN_OPTIONS.find((entry) => entry.value === domain) || DOMAIN_OPTIONS[0];

  const fetchMemories = async (selectedDomainName = domain) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/memory?domain=${encodeURIComponent(selectedDomainName)}`);
      const data = await response.json();
      if (data.memories) setMemories(data.memories);
    } catch (error) {
      console.error('Failed to fetch memories:', error);
    }
  };

  const fetchDocuments = async (selectedDomainName = domain) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/documents?domain=${encodeURIComponent(selectedDomainName)}`);
      const data = await response.json();
      if (data.documents) setDocuments(data.documents);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  };

  useEffect(() => {
    const loadInitialData = async () => {
      await Promise.all([fetchMemories(domain), fetchDocuments(domain)]);
    };

    void loadInitialData();
  }, [domain]);

  const handleDeleteMemory = async (id) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/memory/${id}`, {
        method: 'DELETE',
      });
      const data = await response.json();
      if (!data.error) await fetchMemories(domain);
    } catch (error) {
      console.error('Failed to delete memory:', error);
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: input, mode: mode, domain: domain })
      });

      const data = await response.json();

      const aiMessage = {
        role: 'ai',
        content: data.reply,
        sources: data.sources
      };

      setMessages((prev) => [...prev, aiMessage]);

      if (mode === 'standard') await fetchMemories(domain);
    } catch (error) {
      console.error('Error:', error);
      setMessages((prev) => [...prev, { role: 'ai', content: 'Error connecting to backend.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploadStatus('Processing PDF...');
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('domain', domain);

    try {
      const response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: formData,
      });
      const data = await response.json();
      if (data.error) {
        setUploadStatus(`Error: ${data.error}`);
      } else {
        setUploadStatus(`Success: ${data.message}`);
        setSelectedFile(null);
        await fetchDocuments();
      }
    } catch {
      setUploadStatus('Upload failed.');
    }
  };

  return (
    <div style={{ display: 'flex', gap: '20px', maxWidth: '1200px', margin: '0 auto', padding: '20px', fontFamily: 'sans-serif' }}>
      
      <div style={{ flex: '2', minWidth: '0' }}>
        <header style={{ borderBottom: '1px solid #ddd', paddingBottom: '15px', marginBottom: '20px' }}>
          <h2 style={{ marginBottom: '10px' }}>{selectedDomain.title}</h2>
          <div style={{ display: 'flex', gap: '20px', flexWrap: 'wrap', alignItems: 'center' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px' }}>
              Domain
              <select value={domain} onChange={(e) => setDomain(e.target.value)} style={{ padding: '6px 10px', borderRadius: '6px', border: '1px solid #ccc' }}>
                {DOMAIN_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            </label>
            <label style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <input type="radio" value="standard" checked={mode === 'standard'} onChange={() => setMode('standard')} /> Standard Memory
            </label>
            <label style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <input type="radio" value="paper" checked={mode === 'paper'} onChange={() => setMode('paper')} /> Paper RAG
            </label>
          </div>
        </header>

        <div style={{ padding: '15px', backgroundColor: '#eef2f5', borderRadius: '8px', marginBottom: '20px', border: '1px dashed #ccc' }}>
          <h4 style={{ marginBottom: '10px', color: '#333' }}>Add Research Paper</h4>
          <form onSubmit={handleFileUpload} style={{ display: 'flex', gap: '10px' }}>
            <input type="file" accept="application/pdf" onChange={(e) => setSelectedFile(e.target.files[0])} style={{ fontSize: '14px' }}/>
            <button type="submit" disabled={!selectedFile} style={{ padding: '8px 16px', backgroundColor: selectedFile ? '#17a2b8' : '#ccc', color: 'white', border: 'none', borderRadius: '4px', cursor: selectedFile ? 'pointer' : 'not-allowed' }}>
              Upload
            </button>
          </form>
          {uploadStatus && <p style={{ fontSize: '13px', marginTop: '10px', color: uploadStatus.includes('Error') ? 'red' : 'green' }}>{uploadStatus}</p>}
        </div>

        <div style={{ height: '45vh', overflowY: 'auto', border: '1px solid #e0e0e0', padding: '15px', marginBottom: '20px', borderRadius: '8px', backgroundColor: '#fafafa' }}>
          {messages.length === 0 ? <p style={{ color: '#888', textAlign: 'center' }}>Start chatting...</p> : 
            messages.map((msg, idx) => (
              <div key={idx} style={{ margin: '12px 0', textAlign: msg.role === 'user' ? 'right' : 'left' }}>
                <div style={{ 
                  display: 'inline-block', padding: '10px 16px', borderRadius: '12px', 
                  backgroundColor: msg.role === 'user' ? '#007bff' : '#e9ecef', 
                  color: msg.role === 'user' ? '#ffffff' : '#212529', 
                  maxWidth: '80%', textAlign: 'left', fontSize: '14px' 
                }}>
                  <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                  
                  {/* UPDATED: SOURCE CITATIONS COLLAPSIBLE */}
                  {msg.sources && msg.sources.length > 0 && (
                    <div style={{ marginTop: '12px', borderTop: '1px solid #ccc', paddingTop: '8px' }}>
                      <details>
                        <summary style={{ fontSize: '12px', fontWeight: 'bold', cursor: 'pointer', color: '#555' }}>
                          View Sources ({msg.sources.length})
                        </summary>
                        <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                          {msg.sources.map((src, i) => (
                            <div key={i} style={{ backgroundColor: '#fff', padding: '8px', borderRadius: '4px', border: '1px solid #ddd', fontSize: '12px' }}>
                              <strong style={{ color: '#007bff' }}>📄 {src.title}</strong>
                              <span style={{ color: '#888', marginLeft: '5px' }}>(Match: {(src.score * 100).toFixed(1)}%)</span>
                              <p style={{ marginTop: '4px', color: '#555', fontStyle: 'italic' }}>"{src.text}"</p>
                            </div>
                          ))}
                        </div>
                      </details>
                    </div>
                  )}
                  
                </div>
              </div>
            ))
          }
          {isLoading && <p style={{ color: '#666', fontStyle: 'italic' }}>Thinking...</p>}
        </div>

        <form onSubmit={sendMessage} style={{ display: 'flex', gap: '10px' }}>
          <input type="text" value={input} onChange={(e) => setInput(e.target.value)} placeholder={`Type in ${mode} mode...`} style={{ flexGrow: 1, padding: '12px', borderRadius: '6px', border: '1px solid #ccc' }} />
          <button type="submit" disabled={isLoading} style={{ padding: '12px 24px', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer' }}>Send</button>
        </form>
      </div>

      <div style={{ flex: '1', minWidth: '300px', backgroundColor: '#f8f9fa', border: '1px solid #e0e0e0', borderRadius: '8px', padding: '20px', height: '85vh', overflowY: 'auto' }}>
        
        <h3 style={{ borderBottom: '2px solid #007bff', paddingBottom: '10px', marginBottom: '15px' }}>{selectedDomain.memoryTitle}</h3>
        {memories.length === 0 ? (
          <p style={{ color: '#888', fontSize: '14px' }}>No memories stored for this {selectedDomain.label.toLowerCase()} domain yet.</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {memories.map((mem) => (
              <div key={mem.id} style={{ backgroundColor: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #ddd', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '11px', fontWeight: 'bold', textTransform: 'uppercase', color: '#007bff', backgroundColor: '#e9ecef', padding: '3px 8px', borderRadius: '4px' }}>
                    {mem.category}
                  </span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '10px', fontWeight: 'bold', color: '#495057', backgroundColor: '#f1f3f5', padding: '3px 7px', borderRadius: '999px', textTransform: 'capitalize' }}>
                      {mem.domain || 'research'}
                    </span>
                    <button onClick={() => handleDeleteMemory(mem.id)} style={{ background: 'none', border: 'none', color: '#dc3545', cursor: 'pointer', fontSize: '16px', padding: '0 4px' }} title="Delete Memory">×</button>
                  </div>
                </div>
                <p style={{ fontSize: '14px', margin: 0, color: '#333' }}>{mem.fact}</p>
              </div>
            ))}
          </div>
        )}

        <div style={{ marginTop: '30px' }}>
          <h3 style={{ borderBottom: '2px solid #17a2b8', paddingBottom: '10px', marginBottom: '15px' }}>{selectedDomain.documentTitle}</h3>
          {documents.length === 0 ? (
            <p style={{ color: '#888', fontSize: '14px' }}>No papers uploaded for this {selectedDomain.label.toLowerCase()} domain yet.</p>
          ) : (
            <ul style={{ listStyleType: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {documents.map((doc, idx) => (
                <li key={idx} style={{ backgroundColor: '#e9ecef', padding: '8px 12px', borderRadius: '4px', fontSize: '13px', color: '#333', wordBreak: 'break-word', border: '1px solid #ddd' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', alignItems: 'center' }}>
                    <span>📄 {doc.title}</span>
                    <span style={{ fontSize: '11px', color: '#555', backgroundColor: '#fff', borderRadius: '999px', padding: '2px 7px' }}>
                      {doc.chunk_count} chunks
                    </span>
                  </div>
                  <div style={{ marginTop: '6px' }}>
                    <span style={{ fontSize: '10px', fontWeight: 'bold', color: '#495057', backgroundColor: '#f1f3f5', padding: '3px 7px', borderRadius: '999px', textTransform: 'capitalize' }}>
                      {doc.domain || domain}
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

      </div>

    </div>
  );
}

export default App;
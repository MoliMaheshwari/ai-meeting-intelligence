import React, { useState, useEffect } from 'react';

function App() {
  const [file, setFile] = useState(null);
  const [transcript, setTranscript] = useState('');
  const [uploading, setUploading] = useState(false);
  const [meetings, setMeetings] = useState([]);
  const [summaryByMeeting, setSummaryByMeeting] = useState({});
  const [summarizing, setSummarizing] = useState(null);
  const [darkMode, setDarkMode] = useState(false);
  const [activeTab, setActiveTab] = useState('transcription');
  const [tasks, setTasks] = useState([]);

  // Fetch meetings & tasks
  useEffect(() => {
    fetch('http://127.0.0.1:5000/api/meetings').then(r => r.json()).then(setMeetings);
    fetch('http://127.0.0.1:5000/api/tasks').then(r => r.json()).then(setTasks);
  }, []);

  const handleFileChange = (e) => setFile(e.target.files[0]);

  const upload = async () => {
    if (!file) return alert('Choose a file first');
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('http://127.0.0.1:5000/api/upload', { method: 'POST', body: formData });
      const data = await res.json();
      if (res.ok) {
        setTranscript(data.transcript || '');
        const mres = await fetch('http://127.0.0.1:5000/api/meetings');
        setMeetings(await mres.json());
      } else {
        alert(data.error || 'Upload failed');
      }
    } finally {
      setUploading(false);
    }
  };

  const summarize = async (id) => {
    setSummarizing(id);
    const res = await fetch(`http://127.0.0.1:5000/api/summarize/${id}`);
    const data = await res.json();
    if (res.ok) {
      setSummaryByMeeting(prev => ({ ...prev, [id]: data.summary }));
    } else alert(data.error);
    setSummarizing(null);
  };

  const extractTasks = async () => {
    if (meetings.length === 0) return alert("No meetings yet!");
    const latestId = meetings[0].id;
    const res = await fetch(`http://127.0.0.1:5000/api/extract_tasks/${latestId}`, { method: "POST" });
    const data = await res.json();
    if (res.ok) {
      alert(`Extracted ${data.extracted.length} tasks!`);
      const t = await fetch('http://127.0.0.1:5000/api/tasks');
      setTasks(await t.json());
    } else alert(data.error);
  };

  const toggleTask = async (id) => {
    const res = await fetch(`http://127.0.0.1:5000/api/tasks/${id}/toggle`, { method: "POST" });
    const data = await res.json();
    setTasks(tasks.map(t => t.id === id ? { ...t, status: data.new_status } : t));
  };

  // Colors
  const colors = darkMode
    ? { background: '#121212', text: '#f1f1f1', card: '#1e1e1e', subCard: '#2a2a2a', nav: '#1f1f1f' }
    : { background: '#f4f6f9', text: '#222', card: '#fff', subCard: '#fafafa', nav: '#ffffff' };

  return (
    <div style={{ background: colors.background, minHeight: '100vh', color: colors.text, fontFamily: 'Segoe UI, Arial, sans-serif' }}>
      {/* Navbar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px 24px', background: colors.nav, boxShadow: '0 2px 5px rgba(0,0,0,0.2)' }}>
        <h2>📝 AI Meeting Assistant</h2>
        <div style={{ display: 'flex', gap: 10 }}>
          {['transcription','summaries','tasks'].map(tab => (
            <button key={tab} onClick={() => setActiveTab(tab)}
              style={{
                background: activeTab === tab ? '#007bff' : 'transparent',
                color: activeTab === tab ? '#fff' : colors.text,
                border: 'none', borderRadius: 5, padding: '6px 12px', cursor: 'pointer'
              }}>
              {tab.charAt(0).toUpperCase()+tab.slice(1)}
            </button>
          ))}
          <button onClick={() => setDarkMode(!darkMode)}
            style={{ background: darkMode ? '#ffc107' : '#333', color: darkMode ? '#000' : '#fff', border: 'none', borderRadius: 5, padding: '6px 12px' }}>
            {darkMode ? '🌞 Light' : '🌙 Dark'}
          </button>
        </div>
      </div>

      <div style={{ padding: 30 }}>
        {/* Transcription Tab */}
        {activeTab === 'transcription' && (
          <>
            <h3>Upload & Transcribe</h3>
            <div style={{ display: 'flex', marginBottom: 20 }}>
              <input type="file" accept="audio/*" onChange={handleFileChange} />
              <button onClick={upload} disabled={uploading}
                style={{ marginLeft: 10, padding: '8px 16px', background: uploading ? '#999' : '#28a745', color: '#fff', border: 'none', borderRadius: 5 }}>
                {uploading ? '⏳ Uploading...' : '⬆️ Upload & Transcribe'}
              </button>
            </div>
            <h3>Latest Transcript</h3>
            <div style={{ background: colors.card, padding: 15, borderRadius: 8, boxShadow: '0 2px 5px rgba(0,0,0,0.2)', maxHeight: 250, overflowY: 'auto' }}>
              {transcript || 'No transcript yet.'}
            </div>
          </>
        )}

        {/* Summaries Tab */}
        {activeTab === 'summaries' && (
          <>
            <h3>Meeting Summaries</h3>
            <div style={{ display: 'grid', gap: 20 }}>
              {meetings.map(m => (
                <div key={m.id} style={{ background: colors.card, padding: 15, borderRadius: 8, boxShadow: '0 2px 5px rgba(0,0,0,0.2)' }}>
                  <strong>ID {m.id}</strong> — <em>{new Date(m.date).toLocaleString()}</em>
                  <div style={{ marginTop: 10, padding: 10, background: colors.subCard, borderRadius: 5, maxHeight: 150, overflowY: 'auto' }}>
                    {m.transcript}
                  </div>
                  <button onClick={() => summarize(m.id)} disabled={summarizing === m.id}
                    style={{ marginTop: 10, padding: '6px 14px', background: summarizing === m.id ? '#999' : '#007bff', color: '#fff', border: 'none', borderRadius: 5 }}>
                    {summarizing === m.id ? '⏳ Summarizing...' : '✨ Summarize'}
                  </button>
                  {summaryByMeeting[m.id] && (
                    <div style={{ marginTop: 12, padding: 12, background: '#eef6ff', borderRadius: 5 }}>
                      <strong>📌 Summary</strong>
                      <p style={{ whiteSpace: 'pre-wrap', marginTop: 5 }}>{summaryByMeeting[m.id]}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}

        {/* Tasks Tab */}
        {activeTab === 'tasks' && (
          <>
            <h3>Tasks & Action Items</h3>
            <button onClick={extractTasks}
              style={{ padding: '6px 12px', marginBottom: 15, background: '#17a2b8', color: 'white', border: 'none', borderRadius: 5 }}>
              ⚡ Extract Tasks (Latest Meeting)
            </button>
            <div style={{ display: 'grid', gap: 10 }}>
              {tasks.map(t => (
                <div key={t.id} style={{ background: colors.card, padding: 10, borderRadius: 5, boxShadow: '0 1px 3px rgba(0,0,0,0.1)' }}>
                  <p><strong>{t.owner}</strong>: {t.description}</p>
                  <p>Status: <em>{t.status}</em></p>
                  <button onClick={() => toggleTask(t.id)}
                    style={{ padding: '4px 10px', background: t.status === "done" ? '#ffc107' : '#28a745', color: 'white', border: 'none', borderRadius: 5 }}>
                    {t.status === "done" ? "Mark Pending" : "Mark Done"}
                  </button>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default App;

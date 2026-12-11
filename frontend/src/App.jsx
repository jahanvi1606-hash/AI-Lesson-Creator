
import { useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

function normalizeResearch(data) {
  return {
    websites: Array.isArray(data?.websites) ? data.websites : [],
    books: Array.isArray(data?.books) ? data.books : [],
    videos: Array.isArray(data?.videos) ? data.videos : [],
    errors: Array.isArray(data?.errors) ? data.errors : []
  }
}

// Render AI-generated Markdown as real headings, paragraphs, lists and code.
// Markdown is displayed as React elements (not injected as raw HTML).
function FormattedLesson({ content }) {
  return (
    <div style={{ fontSize: '14px', lineHeight: 1.8, overflowWrap: 'anywhere', color: 'inherit' }}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => (
            <h2 style={{ fontSize: '24px', lineHeight: 1.3, margin: '22px 0 12px', color: 'var(--primary)' }}>{children}</h2>
          ),
          h2: ({ children }) => (
            <h3 style={{ fontSize: '20px', lineHeight: 1.4, margin: '24px 0 12px', color: 'var(--primary)' }}>{children}</h3>
          ),
          h3: ({ children }) => (
            <h4 style={{ fontSize: '16px', lineHeight: 1.4, margin: '20px 0 8px', fontWeight: 700 }}>{children}</h4>
          ),
          h4: ({ children }) => (
            <h5 style={{ fontSize: '14px', margin: '16px 0 7px', fontWeight: 700 }}>{children}</h5>
          ),
          p: ({ children }) => <p style={{ margin: '0 0 13px' }}>{children}</p>,
          ul: ({ children }) => <ul style={{ paddingLeft: '25px', margin: '6px 0 15px' }}>{children}</ul>,
          ol: ({ children }) => <ol style={{ paddingLeft: '25px', margin: '6px 0 15px' }}>{children}</ol>,
          li: ({ children }) => <li style={{ marginBottom: '6px' }}>{children}</li>,
          pre: ({ children }) => (
            <pre style={{ padding: '15px', margin: '12px 0 18px', background: 'rgba(100, 70, 96, 0.07)', border: '1px solid rgba(100, 70, 96, 0.15)', borderRadius: '9px', overflowX: 'auto', fontSize: '12px', lineHeight: 1.65 }}>
              {children}
            </pre>
          ),
          code: ({ children, className }) => (
            <code className={className} style={{ fontFamily: 'Consolas, monospace', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{children}</code>
          ),
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--primary)', textDecoration: 'underline', overflowWrap: 'anywhere' }}>{children}</a>
          ),
          blockquote: ({ children }) => (
            <blockquote style={{ margin: '12px 0', padding: '8px 16px', borderLeft: '3px solid var(--primary)', background: 'rgba(100, 70, 96, 0.04)' }}>{children}</blockquote>
          ),
          hr: () => <hr style={{ border: 0, borderTop: '1px solid rgba(100, 70, 96, 0.2)', margin: '24px 0' }} />,
          table: ({ children }) => (
            <div style={{ overflowX: 'auto', margin: '12px 0 18px' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>{children}</table>
            </div>
          ),
          th: ({ children }) => <th style={{ textAlign: 'left', padding: '8px', border: '1px solid rgba(100, 70, 96, 0.2)' }}>{children}</th>,
          td: ({ children }) => <td style={{ padding: '8px', border: '1px solid rgba(100, 70, 96, 0.2)' }}>{children}</td>
        }}
      >
        {content || 'No lesson content yet.'}
      </ReactMarkdown>
    </div>
  )
}

function App() {
  const [lessonTitle, setLessonTitle] = useState('')
  const [learningObjective, setLearningObjective] = useState('')
  const [lessonDuration, setLessonDuration] = useState('45')
  const [customDuration, setCustomDuration] = useState('')
  const [generatedDuration, setGeneratedDuration] = useState(45)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [research, setResearch] = useState(null)

  const [lessonContent, setLessonContent] = useState('')
  const [showEditor, setShowEditor] = useState(false)
  const [savedLessonId, setSavedLessonId] = useState(null)
  const [saving, setSaving] = useState(false)
  const [saveMessage, setSaveMessage] = useState('')
  const [saveError, setSaveError] = useState('')

  const [savedLessons, setSavedLessons] = useState([])
  const [selectedLessonId, setSelectedLessonId] = useState('')
  const [loadingLesson, setLoadingLesson] = useState(false)
  const [qcReports, setQcReports] = useState({ qc1: null, qc2: null })
  const [qcRunning, setQcRunning] = useState('')
  const [qcError, setQcError] = useState('')
  const [qcMessage, setQcMessage] = useState('')
  const [qcStale, setQcStale] = useState({ qc1: false, qc2: false })
  const [unsaved, setUnsaved] = useState(false)
  const [previewOpen, setPreviewOpen] = useState(false)
  const [editorMode, setEditorMode] = useState('preview')

  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('lesson-theme') || 'terra'
  })

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('lesson-theme', theme)
  }, [theme])

  useEffect(() => {
    async function loadLessonList() {
      try {
        const response = await fetch(`${API_URL}/lessons`)

        if (!response.ok) return

        const data = await response.json()

        if (Array.isArray(data)) {
          setSavedLessons(data)
        }
      } catch {
        // The list can be refreshed after the backend is available.
      }
    }

    loadLessonList()
  }, [])

  function markEdited() {
    setUnsaved(true)
    setQcStale({ qc1: true, qc2: true })
    setQcMessage('')
  }

  function clearAudits() {
    setQcReports({ qc1: null, qc2: null })
    setQcStale({ qc1: false, qc2: false })
    setQcError('')
    setQcMessage('')
  }

  function updateTitle(value) {
    setLessonTitle(value)
    setResearch(null)
    setError('')
    setSaveMessage('')
    markEdited()
  }

  function updateObjective(value) {
    setLearningObjective(value)
    setResearch(null)
    setError('')
    setSaveMessage('')
    markEdited()
  }

  async function handleGenerate(event) {
    event.preventDefault()

    if (!lessonTitle.trim() || !learningObjective.trim()) {
      setError(
        'Please enter both the lesson title and learning objective.'
      )
      return
    }

    setError('')
    setLoading(true)

    const controller = new AbortController()
    const timeout = setTimeout(
      () => controller.abort(),
      90000
    )

    try {
      const params = new URLSearchParams({
        title: lessonTitle.trim(),
        objective: learningObjective.trim()
      })

      const response = await fetch(
        `${API_URL}/research?${params.toString()}`,
        { signal: controller.signal }
      )

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(
          data.detail || 'Unable to retrieve research sources.'
        )
      }

      const data = await response.json()
      setResearch(normalizeResearch(data))
      setLessonContent('')
      setEditorMode('preview')
      setPreviewOpen(false)
      setShowEditor(true)
      setSavedLessonId(null)
      setSelectedLessonId('')
      setSaveMessage('')
      setUnsaved(true)
      clearAudits()

    } catch (err) {
      setError(
        err.name === 'AbortError'
          ? 'Research timed out. Please try again.'
          : err.message || 'Research failed. Please retry.'
      )
    } finally {
      clearTimeout(timeout)
      setLoading(false)
    }
  }

  
  async function handleGenerateLesson() {
    if (!research) {
      setError('Please research the lesson first.')
      return
    }
    const duration = Number(
  lessonDuration === 'custom' ? customDuration : lessonDuration
)

if (!Number.isInteger(duration) || duration < 5 || duration > 300) {
  setError('Please enter a valid lesson duration between 5 and 300 minutes.')
  return
}

    setLoading(true)
    setError('')
    setSaveMessage('')

    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 180000)

    try {
      const response = await fetch(`${API_URL}/generate-lesson`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
  title: lessonTitle.trim(),
  learning_objective: learningObjective.trim(),
  duration: Number(
    lessonDuration === 'custom' ? customDuration : lessonDuration
  ),
  research
}),
        signal: controller.signal
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'AI lesson generation failed.')
      }

      if (!data.content) {
        throw new Error('AI returned an empty lesson.')
      }

      setLessonContent(data.content)
      setGeneratedDuration(data.duration_minutes ?? duration)
      setEditorMode('preview')
      setShowEditor(true)
      setSavedLessonId(null)
      setSelectedLessonId('')
      setUnsaved(true)
      clearAudits()
      setSaveMessage('AI lesson generated! Review and save it.')

    } catch (err) {
      setError(
        err.name === 'AbortError'
          ? 'AI generation timed out. Please retry.'
          : err.message || 'Unable to generate lesson.'
      )
    } finally {
      clearTimeout(timeout)
      setLoading(false)
    }
  }


  async function runQualityCheck(layer) {
    if (!lessonTitle.trim() || !learningObjective.trim() || !lessonContent.trim()) {
      setQcError('Enter a title, learning objective and lesson content first.')
      return
    }
    if (layer === 'qc1' && !research) {
      setQcError('Research sources are needed for the factual accuracy audit.')
      return
    }

    setQcRunning(layer)
    setQcError('')
    setQcMessage('')
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 180000)

    try {
      const response = await fetch(`${API_URL}/${layer}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
  title: lessonTitle.trim(),
  learning_objective: learningObjective.trim(),
  content: lessonContent,
 duration: generatedDuration,
  research: research || normalizeResearch({})
}),
        signal: controller.signal
      })
      const report = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(report.detail || 'Quality control failed.')
      }
      if (!Array.isArray(report.issues)) {
        throw new Error('Audit did not return a valid issues list.')
      }
      setQcReports((prev) => ({ ...prev, [layer]: report }))
      setQcStale((prev) => ({ ...prev, [layer]: false }))
      setUnsaved(true)
      setQcMessage(`${layer === 'qc1' ? 'Factual accuracy' : 'Instructional quality'} report ready. Review and save the lesson to preserve it.`)
    } catch (err) {
      setQcError(err.name === 'AbortError'
        ? 'Quality control timed out. Retry without losing your lesson.'
        : err.message || 'Quality control failed. Please retry.')
    } finally {
      clearTimeout(timeout)
      setQcRunning('')
    }
  }

  async function refreshSavedLessons() {
    try {
      const response = await fetch(`${API_URL}/lessons`)

      if (!response.ok) {
        throw new Error('Unable to retrieve saved lessons.')
      }

      const data = await response.json()
      setSavedLessons(Array.isArray(data) ? data : [])

    } catch (err) {
      setSaveError(err.message)
    }
  }

  async function handleSaveLesson() {
    if (!lessonTitle.trim() || !learningObjective.trim()) {
      setSaveError(
        'Please enter a lesson title and learning objective.'
      )
      return
    }

    setSaving(true)
    setSaveError('')
    setSaveMessage('')

    const lesson = {
      title: lessonTitle.trim(),
      learning_objective: learningObjective.trim(),
      content: lessonContent,
      duration_minutes: generatedDuration,
      research: research || normalizeResearch({}),
      qc1: qcStale.qc1 ? null : qcReports.qc1,
      qc2: qcStale.qc2 ? null : qcReports.qc2
    }

    if (savedLessonId) {
      lesson.id = savedLessonId
    }

    try {
      const response = await fetch(`${API_URL}/lessons`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(lesson)
      })

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(
          data.detail || 'Unable to save lesson.'
        )
      }

      const saved = await response.json()

      setSavedLessonId(saved.id)
      setSelectedLessonId(saved.id)
      setUnsaved(false)
      setSaveMessage('Lesson saved successfully.')

      await refreshSavedLessons()

    } catch (err) {
      setSaveError(
        err.message || 'Unable to save the lesson.'
      )
    } finally {
      setSaving(false)
    }
  }

  async function handleLoadLesson() {
    if (!selectedLessonId) return

    setLoadingLesson(true)
    setSaveError('')
    setSaveMessage('')

    try {
      const response = await fetch(
        `${API_URL}/lessons/${encodeURIComponent(selectedLessonId)}`
      )

      if (!response.ok) {
        throw new Error('Unable to open the saved lesson.')
      }

      const lesson = await response.json()

      setLessonTitle(lesson.title || '')
      setLearningObjective(
        lesson.learning_objective || lesson.objective || ''
      )
      setLessonContent(lesson.content || '')
      const savedDuration = Number(lesson.duration_minutes ?? 45)
setGeneratedDuration(savedDuration)
setLessonDuration('custom')
setCustomDuration(String(savedDuration))
      setEditorMode('preview')

      setResearch(
        lesson.research
          ? normalizeResearch(lesson.research)
          : null
      )

      setSavedLessonId(lesson.id)
      setQcReports({
        qc1: lesson.qc1 || lesson.qc_reports?.qc1 || null,
        qc2: lesson.qc2 || lesson.qc_reports?.qc2 || null
      })
      setQcStale({ qc1: false, qc2: false })
      setQcError('')
      setQcMessage('')
      setUnsaved(false)
      setShowEditor(true)
      setError('')
      setSaveMessage('Saved lesson loaded successfully.')

    } catch (err) {
      setSaveError(err.message)
    } finally {
      setLoadingLesson(false)
    }
  }

  const sourceGroups = research ? [
    {
      key: 'websites',
      label: 'Website References',
      items: research.websites
    },
    {
      key: 'books',
      label: 'Book References',
      items: research.books
    },
    {
      key: 'videos',
      label: 'YouTube Videos',
      items: research.videos
    }
  ] : []

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <div className="brand-icon" aria-hidden="true">
            <span className="brand-icon-book"></span>
            <span className="brand-icon-spark">✦</span>
          </div>

          <div className="brand-text">
            <span className="brand-title">
              AI-Lesson-Creator
            </span>
            <span className="brand-subtitle">
              Smart lesson design workspace
            </span>
          </div>
        </div>

        <div className="theme-switcher">
          <label
            htmlFor="theme-select"
            className="theme-label"
          >
            <span
              className="theme-label-icon"
              aria-hidden="true"
            >
              🎨
            </span>
            <span>Themes</span>
          </label>

          <select
            id="theme-select"
            className="theme-select"
            value={theme}
            onChange={(event) =>
              setTheme(event.target.value)
            }
          >
            <option value="lavender">
              Lavender Bloom
            </option>
            <option value="terra">
              Terra & Sage
            </option>
          </select>
        </div>
      </header>

      <main className="main-content">
        <div className="intro">
          <span className="eyebrow">
            LESSON WORKSPACE
          </span>

          <h1>Create a New Lesson</h1>

          <p>
  Generate a well-researched, structured
  lesson based on your teaching objectives
  and preferred duration.
</p>
        </div>

        <form
          className="lesson-form"
          onSubmit={handleGenerate}
        >
          <div className="form-heading">
            <h2>Lesson Details</h2>
            <p>
              Enter the information below to get started.
            </p>
          </div>

          <div className="form-group">
            <label htmlFor="lessonTitle">
              Lesson Title
            </label>

            <input
              id="lessonTitle"
              type="text"
              placeholder="e.g. HTTP Requests and Responses"
              value={lessonTitle}
              onChange={(event) =>
                updateTitle(event.target.value)
              }
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="learningObjective">
              Learning Objective
            </label>

            <textarea
              id="learningObjective"
              rows="5"
              placeholder="Describe what students should understand after the lesson..."
              value={learningObjective}
              onChange={(event) =>
                updateObjective(event.target.value)
              }
              disabled={loading}
            />
          </div>

          <div className="form-group">
  <label htmlFor="lessonDuration">
    Lesson Duration
  </label>

  <select
    id="lessonDuration"
    value={lessonDuration}
    onChange={(e) => setLessonDuration(e.target.value)}
    disabled={loading}
    style={{ width: '100%', padding: '12px', borderRadius: '8px' }}
  >
    <option value="15">15 minutes</option>
    <option value="30">30 minutes</option>
    <option value="45">45 minutes (Default)</option>
    <option value="60">60 minutes</option>
    <option value="90">90 minutes</option>
    <option value="120">120 minutes</option>
    <option value="custom">Custom Duration</option>
  </select>

  {lessonDuration === 'custom' && (
    <input
      type="number"
      min="5"
      max="300"
      placeholder="Enter duration in minutes"
      value={customDuration}
      onChange={(e) => setCustomDuration(e.target.value)}
      disabled={loading}
      required
      style={{ marginTop: '12px' }}
    />
  )}
</div>

          {error && (
            <p className="error-message" role="alert">
              {error}
            </p>
          )}

          <button
            className="generate-button"
            type="submit"
            disabled={loading}
          >
            {loading
              ? 'Researching sources...'
              : '✦ Research Sources'}
          </button>
        </form>

        <section
          className="lesson-form"
          style={{ marginTop: '28px' }}
          aria-label="Saved Lessons"
        >
          <div className="form-heading">
            <h2>Saved Lessons</h2>
            <p>
              Reopen a previously saved lesson and
              continue editing.
            </p>
          </div>

          <div className="form-group">
            <label htmlFor="savedLesson">
              Select a saved lesson
            </label>

            <select
              id="savedLesson"
              className="theme-select"
              value={selectedLessonId}
              onChange={(event) =>
                setSelectedLessonId(event.target.value)
              }
              style={{ width: '100%' }}
            >
              <option value="">
                Choose a lesson
              </option>

              {savedLessons.map((lesson) => (
                <option
                  key={lesson.id}
                  value={lesson.id}
                >
                  {lesson.title || 'Untitled lesson'}
                </option>
              ))}
            </select>
          </div>

          <button
            className="generate-button"
            type="button"
            disabled={!selectedLessonId || loadingLesson}
            onClick={handleLoadLesson}
          >
            {loadingLesson
              ? 'Opening lesson...'
              : 'Open Saved Lesson'}
          </button>
        </section>

        {research && (
          <section
            className="research-results"
            aria-label="Research Results"
          >
            <div className="intro">
              <span className="eyebrow">
                RESEARCH COMPLETE
              </span>

              <h1>Research References</h1>

              <p>
                Sources collected for your lesson.
                Review the references before using
                them to create educational content.
              </p>
            </div>

            {sourceGroups.map((group) => (
              <div
                className="lesson-form research-group"
                key={group.key}
              >
                <div className="form-heading">
                  <h2>{group.label}</h2>
                  <p>
                    {group.items.length} sources found
                  </p>
                </div>

                {group.items.length === 0 && (
                  <p>
                    No sources were retrieved
                    in this category.
                  </p>
                )}

                {group.items.map((item, index) => (
                  <article
                    className="research-item"
                    key={`${group.key}-${item.url || index}`}
                  >
                    <h3>
                      {item.title || 'Untitled source'}
                    </h3>

                    {item.authors?.length > 0 && (
                      <p>
                        Author: {item.authors.join(', ')}
                      </p>
                    )}

                    {item.published_date && (
                      <p>
                        Published: {item.published_date}
                      </p>
                    )}

                    {item.description && (
                      <p>{item.description}</p>
                    )}

                    {item.content && (
                      <details>
                        <summary>
                          View extracted source text
                        </summary>
                        <p>{item.content}</p>
                      </details>
                    )}

                    {item.url && (
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Open Source
                      </a>
                    )}
                  </article>
                ))}
              </div>
            ))}

            {research.errors.length > 0 && (
              <div
                className="error-message"
                role="alert"
              >
                <strong>
                  Research warnings:
                </strong>

                {research.errors.map(
                  (message, index) => (
                    <p key={index}>{message}</p>
                  )
                )}
              </div>
            )}
          </section>
        )}

        {showEditor && (
          <section
            className="lesson-form"
            style={{ marginTop: '30px' }}
            aria-label="Lesson Editor"
          >
            <div className="form-heading">
              <h2>Lesson Editor</h2>

              <p>
                Review, edit and save your lesson. After editing, rerun the QC audits
                to confirm the updated content meets the learning objective.
              </p>
            </div>

            <div className="form-group">
              <label htmlFor="lessonContent">Lesson Content</label>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', margin: '10px 0 14px' }}>
                <button
                  type="button"
                  aria-pressed={editorMode === 'preview'}
                  onClick={() => setEditorMode('preview')}
                  style={{ cursor: 'pointer', border: '1px solid var(--primary)', borderRadius: '8px', padding: '9px 14px', background: editorMode === 'preview' ? 'var(--primary)' : 'transparent', color: editorMode === 'preview' ? 'white' : 'var(--primary)', fontWeight: 600 }}
                >
                  Formatted View
                </button>
                <button
                  type="button"
                  aria-pressed={editorMode === 'edit'}
                  onClick={() => setEditorMode('edit')}
                  style={{ cursor: 'pointer', border: '1px solid var(--primary)', borderRadius: '8px', padding: '9px 14px', background: editorMode === 'edit' ? 'var(--primary)' : 'transparent', color: editorMode === 'edit' ? 'white' : 'var(--primary)', fontWeight: 600 }}
                >
                  Edit Text
                </button>
              </div>
              {editorMode === 'edit' ? (
                <textarea
                  id="lessonContent"
                  rows="15"
                  value={lessonContent}
                  placeholder="Enter or edit your lesson here. Markdown formatting is supported."
                  onChange={(event) => {
                    setLessonContent(event.target.value)
                    setSaveMessage('')
                    markEdited()
                  }}
                />
              ) : (
                <div
                  role="region"
                  aria-label="Formatted lesson content"
                  style={{ padding: '20px', border: '1px solid rgba(100, 70, 96, 0.18)', borderRadius: '10px', minHeight: '300px', maxHeight: '550px', overflowY: 'auto' }}
                >
                  <FormattedLesson content={lessonContent} />
                </div>
              )}
            </div>

            {saveError && (
              <p
                className="error-message"
                role="alert"
              >
                {saveError}
              </p>
            )}

            {saveMessage && (
              <p
                role="status"
                style={{
                  color: 'var(--primary)',
                  marginBottom: '16px',
                  fontSize: '14px'
                }}
              >
                {saveMessage}
              </p>
            )}

            <button
              className="generate-button"
              type="button"
              onClick={handleSaveLesson}
              disabled={saving}
            >
              {saving
                ? 'Saving lesson...'
                : 'Save Lesson'}
                
            </button>

            <button
  className="generate-button"
  type="button"
  onClick={() =>
    window.open(
      `${API_URL}/lessons/${savedLessonId}/export/lesson`,
      '_blank'
    )
  }
  disabled={!savedLessonId || unsaved}
  style={{ marginTop: '12px' }}
>

  Download Lesson PDF
</button>

<button
  className="generate-button"
  type="button"
  onClick={handleGenerateLesson}
  disabled={!research || loading}
  style={{ marginTop: '12px' }}
>
  {loading ? 'Processing...' : '✦ Generate AI Lesson'}
</button>

          </section>
        )}

        {showEditor && (
          <section
            className="lesson-form"
            style={{ marginTop: '30px' }}
            aria-label="Quality Control and Final Preview"
          >
            <div className="form-heading">
              <h2>Quality Control Reports</h2>
              <p>Run both independent audits and review their recommendations.</p>
            </div>

            <button
              className="generate-button"
              type="button"
              onClick={() => runQualityCheck('qc1')}
              disabled={!!qcRunning || loading || saving || !lessonContent.trim() || !research}
            >
              {qcRunning === 'qc1' ? 'Checking factual accuracy...' : 'Run QC 1 — Factual Accuracy'}
            </button>

            <button
              className="generate-button"
              type="button"
              onClick={() => runQualityCheck('qc2')}
              disabled={!!qcRunning || loading || saving || !lessonContent.trim()}
              style={{ marginTop: '12px' }}
            >
              {qcRunning === 'qc2' ? 'Checking instructional quality...' : 'Run QC 2 — Instructional Quality'}
            </button>

            {qcError && (
              <p className="error-message" role="alert" style={{ marginTop: '16px' }}>
                {qcError}
              </p>
            )}
            {qcMessage && (
              <p role="status" style={{ marginTop: '16px', color: 'var(--primary)' }}>
                {qcMessage}
              </p>
            )}

            {['qc1', 'qc2'].map((layer) => {
              const report = qcReports[layer]
              if (!report) return null
              return (
                <div className="research-item" key={layer} style={{ marginTop: '20px' }}>
                  <h3>{layer === 'qc1' ? 'QC 1: Research and Factual Accuracy' : 'QC 2: Instructional Quality'}</h3>
                  {qcStale[layer] && (
                    <p className="error-message">This report is from an earlier draft. Run this QC again after your edits.</p>
                  )}
                  <p><strong>Summary:</strong> {report.summary}</p>
                  {report.overall_assessment && (
                    <p><strong>Overall assessment:</strong> {report.overall_assessment}</p>
                  )}
                  {report.strengths?.length > 0 && (
                    <div>
                      <h4>Strengths</h4>
                      <ul>
                        {report.strengths.map((strength, index) => <li key={index}>{strength}</li>)}
                      </ul>
                    </div>
                  )}
                  <h4>Issues and recommendations ({report.issues.length})</h4>
                  {report.issues.length === 0 && <p>No issues reported by this audit.</p>}
                  {report.issues.map((item, index) => (
                    <article key={index} style={{ borderTop: '1px solid var(--border, #ddd)', paddingTop: '12px', marginTop: '12px' }}>
                      <p><strong>{item.severity?.toUpperCase() || 'ISSUE'}</strong> — {item.location}</p>
                      <p><strong>Problem:</strong> {item.issue}</p>
                      {item.evidence && <p><strong>Evidence:</strong> {item.evidence}</p>}
                      <p><strong>Suggested improvement:</strong> {item.suggestion}</p>
                      <button
                        type="button"
                        onClick={() => navigator.clipboard.writeText(item.suggestion).then(
                          () => setQcMessage('Suggestion copied. Paste it into your lesson while editing.'),
                          () => setQcError('Copy was blocked. Select and copy the suggestion text instead.')
                        )}
                        style={{ cursor: 'pointer', padding: '8px 12px', marginTop: '6px' }}
                      >
                        Copy suggestion for editing
                      </button>
                    </article>
                  ))}
                  {report.limitations && <p><strong>Audit limitations:</strong> {report.limitations}</p>}
                  <button
                    type="button"
                    className="generate-button"
                    style={{ marginTop: '12px' }}
                    disabled={!savedLessonId || unsaved || qcStale[layer]}
                    onClick={() => window.open(
                      `${API_URL}/lessons/${encodeURIComponent(savedLessonId)}/export/${layer}`,
                      '_blank'
                    )}
                  >
                    Download {layer.toUpperCase()} PDF
                  </button>
                </div>
              )
            })}

            <div style={{ marginTop: '26px' }}>
              <div className="form-heading"><h2>Final Lesson Preview</h2></div>
              <button
                className="generate-button"
                type="button"
                onClick={() => setPreviewOpen(!previewOpen)}
              >
                {previewOpen ? 'Hide Preview' : 'Preview Final Lesson'}
              </button>
              {previewOpen && (
                <div className="research-item" style={{ marginTop: '15px' }}>
                  <h3>{lessonTitle}</h3>
                  <p><strong>Learning objective:</strong> {learningObjective}</p>
                  <p><strong>Target duration:</strong> {generatedDuration} minutes</p>
                  <FormattedLesson content={lessonContent} />
                  <p style={{ marginTop: '20px' }}>
                    <strong>References:</strong> Websites {research?.websites?.length || 0}, books {research?.books?.length || 0}, YouTube videos {research?.videos?.length || 0}
                  </p>
                </div>
              )}
            </div>
          </section>
        )}

        {!showEditor && saveError && (
          <p className="error-message" role="alert">
            {saveError}
          </p>
        )}
      </main>
    </div>
  )
}

export default App

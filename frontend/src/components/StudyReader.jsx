import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ArrowUpRight, Bookmark, Check, Download, Link as LinkIcon, NotebookPen, Search } from 'lucide-react'
import PdfViewer from './PdfViewer'
import StudyNotebook from './StudyNotebook'
import StudyPassageSearch from './StudyPassageSearch'
import { loadStudyNotebook, markStudyBookOpened, notebookMarkdown, parsePage, saveStudyNotebook } from '../lib/studyLibrary'
import './studyReader.css'

export default function StudyReader({ book }) {
  const [params] = useSearchParams()
  const [notebook, setNotebook] = useState(() => loadStudyNotebook(book.slug))
  const [initialPage] = useState(() => parsePage(params.get('page')) || notebook.page || book.study?.openingPage || 1)
  const [page, setPage] = useState(initialPage)
  const [totalPages, setTotalPages] = useState(null)
  const [ready, setReady] = useState(false)
  const [durable, setDurable] = useState(true)
  const [selection, setSelection] = useState(book.study ? 'search' : 'notebook')
  const [notice, setNotice] = useState('')
  const viewer = useRef(null)
  const pendingJump = useRef(null)
  const readerSection = useRef(null)

  const onPageChange = useCallback((nextPage) => {
    setPage(nextPage)
    setNotebook((previous) => previous.page === nextPage ? previous : { ...previous, page: nextPage })
  }, [])

  const handleDocumentReady = useCallback((startingPage, count) => {
    setTotalPages(count)
    setReady(true)
    onPageChange(startingPage)
    markStudyBookOpened(book.slug)
  }, [book.slug, onPageChange])

  const handleStatus = useCallback((status) => {
    if (status === 'loading' || status === 'error') setReady(false)
  }, [])

  useEffect(() => {
    if (ready && pendingJump.current !== null) {
      const target = pendingJump.current
      pendingJump.current = null
      viewer.current?.goToPage(target)
    }
  }, [ready])

  useEffect(() => setDurable(saveStudyNotebook(book.slug, notebook)), [book.slug, notebook])

  function updateEntry(pageNumber, changes) {
    setNotebook((previous) => {
      const current = previous.entries[pageNumber] || {}
      const entry = { ...current, ...changes }
      const entries = { ...previous.entries }
      if (entry.note || entry.quote || entry.bookmarked) entries[pageNumber] = entry
      else delete entries[pageNumber]
      return { ...previous, entries }
    })
  }

  function removeEntry(pageNumber) {
    updateEntry(pageNumber, { note: '', quote: '', bookmarked: false })
  }

  function jumpToPage(pageNumber) {
    if (ready) viewer.current?.goToPage(pageNumber)
    else pendingJump.current = pageNumber
    readerSection.current?.focus({ preventScroll: true })
    readerSection.current?.scrollIntoView({ block: 'nearest' })
  }

  function readerUrl() {
    return `${window.location.origin}/demo/read/${book.slug}`
  }

  async function copyPageLink() {
    try {
      await navigator.clipboard.writeText(`${readerUrl()}?page=${page}`)
      setNotice(`Link to page ${page} copied.`)
    } catch {
      setNotice('Clipboard unavailable. You can open or copy the page link below.')
    }
  }

  function exportNotebook() {
    const blob = new Blob([notebookMarkdown(book, notebook.entries, readerUrl())], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const download = document.createElement('a')
    download.href = url
    download.download = `nextchapter-${book.slug}-notebook.md`
    download.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 2000)
  }

  const bookmarked = Boolean(notebook.entries[page]?.bookmarked)

  return (
    <main className="demo-reader-page study-reader-page">
      <Link to="/demo" className="demo-back-link"><ArrowLeft size={16} /> Study shelf</Link>
      <div className="study-reader-heading">
        <div>
          <p className="study-book-author">{book.author} <span>·</span> {book.year}</p>
          <h1>{book.title}</h1>
        </div>
        <div className="study-reader-actions">
          <button type="button" className="study-secondary-button" onClick={() => updateEntry(page, { bookmarked: !bookmarked })}
            aria-pressed={bookmarked}>
            <Bookmark size={16} fill={bookmarked ? 'currentColor' : 'none'} /> {bookmarked ? 'Bookmarked' : 'Bookmark page'}
          </button>
          <button type="button" className="study-secondary-button" onClick={copyPageLink}>
            <LinkIcon size={16} /> Copy page link
          </button>
          <a className="study-secondary-button" href={`${book.pdf}#page=${page}`} target="_blank" rel="noreferrer">
            <ArrowUpRight size={16} /> Open PDF
          </a>
        </div>
      </div>
      <div className="study-reader-meta">
        <span>Page {page}{totalPages ? ` of ${totalPages}` : ''}</span>
        {totalPages && <progress value={page} max={totalPages} aria-label="Position in this edition" />}
        {notice && <span className="study-notice" role="status">{notice.includes('copied') && <Check size={14} />}{notice}</span>}
        {notice.startsWith('Clipboard unavailable') && <a href={`?page=${page}`} className="study-text-button">Link to this page</a>}
      </div>

      <div className="study-layout">
        <section className="study-pdf-card" aria-label={`PDF reader for ${book.title}`} ref={readerSection} tabIndex={-1}>
          <PdfViewer ref={viewer} pdfSource={book.pdf} initialPage={initialPage}
            onPageChange={onPageChange} onDocumentReady={handleDocumentReady} onLoadStatusChange={handleStatus} />
        </section>
        <aside className="study-panel" aria-label="Study tools">
          <div className="study-tools">
            {book.study && <button type="button" onClick={() => setSelection('search')} aria-pressed={selection === 'search'}>
              <Search size={16} /> Find passages
            </button>}
            <button type="button" onClick={() => setSelection('notebook')} aria-pressed={selection === 'notebook'}>
              <NotebookPen size={16} /> Notebook
            </button>
          </div>
          {book.study && <div hidden={selection !== 'search'}>
            <StudyPassageSearch book={book} currentPage={page} totalPages={totalPages} ready={ready}
              entries={notebook.entries} onOpen={jumpToPage} onSave={({ page, excerpt }) => updateEntry(page, { quote: excerpt })} />
          </div>}
          <div hidden={selection !== 'notebook'}>
            <StudyNotebook page={page} entries={notebook.entries} durable={durable}
              onChange={updateEntry} onRemove={removeEntry} onOpen={jumpToPage} onExport={exportNotebook} />
          </div>
        </aside>
      </div>
      <div className="demo-reader-footer">
        <a href={book.pdf} download>Download PDF <Download size={13} /></a>
        {book.study && <a href="https://www.planetebook.com/" target="_blank" rel="noreferrer">PDF edition from Planet eBook <ArrowUpRight size={13} /></a>}
        <Link to="/sign-in">Sign in for your personal library <ArrowUpRight size={13} /></Link>
      </div>
    </main>
  )
}

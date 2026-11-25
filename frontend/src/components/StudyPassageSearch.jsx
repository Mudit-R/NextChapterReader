import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Bookmark, Search, ShieldCheck } from 'lucide-react'
import { searchStudyPassages } from '../lib/studyLibrary'

function HighlightedExcerpt({ excerpt, query }) {
  const terms = new Set(query.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [])
  return excerpt.split(/([\p{L}\p{N}]+)/gu).map((part, index) =>
    terms.has(part.toLowerCase()) ? <mark key={index}>{part}</mark> : part
  )
}

export default function StudyPassageSearch({ book, currentPage, totalPages, ready, entries, onOpen, onSave }) {
  const [query, setQuery] = useState('')
  const [scope, setScope] = useState('progress')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [searching, setSearching] = useState(false)
  const request = useRef(null)
  const throughPage = scope === 'whole' ? totalPages : currentPage

  useEffect(() => () => request.current?.abort(), [])

  function changeScope(value) {
    request.current?.abort()
    request.current = null
    setScope(value)
    setSearching(false)
    setResult(null)
    setError('')
  }

  async function search(value = query) {
    const submitted = value.trim()
    if (submitted.length < 2 || !throughPage) return
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    const timeout = window.setTimeout(() => controller.abort('timeout'), 45000)
    setError('')
    setResult(null)
    setSearching(true)
    try {
      const data = await searchStudyPassages({
        bookId: book.slug, query: submitted, throughPage, signal: controller.signal,
      })
      if (request.current === controller && !controller.signal.aborted) {
        setResult({ ...data, query: submitted })
      }
    } catch {
      if (request.current === controller && (!controller.signal.aborted || controller.signal.reason === 'timeout')) {
        setError('Passage search is taking longer than expected. Try again in a moment.')
      }
    } finally {
      window.clearTimeout(timeout)
      if (request.current === controller && (!controller.signal.aborted || controller.signal.reason === 'timeout')) {
        setSearching(false)
      }
    }
  }

  const visible = result?.passages.filter(({ page }) => page <= throughPage) || []

  return (
    <section className="study-panel-content" aria-label="Passage search">
      <h2>Find a passage</h2>
      <p className="study-panel-lede">Search this edition for a name, phrase, or idea.</p>
      <form className="study-search-form" onSubmit={(event) => { event.preventDefault(); search() }}>
        <label className="study-search-field">
          <Search aria-hidden="true" size={16} />
          <span className="sr-only">Search this book</span>
          <input value={query} onChange={(event) => setQuery(event.target.value)}
            maxLength={240} placeholder={book.study.query} required />
        </label>
        <button type="submit" className="study-primary-button" disabled={searching || query.trim().length < 2}>Find</button>
      </form>
      <label className="study-scope">
        <ShieldCheck size={15} aria-hidden="true" />
        <span className="sr-only">Search page range</span>
        <select value={scope} onChange={(event) => changeScope(event.target.value)}>
          <option value="progress">Through page {currentPage}</option>
          <option value="whole" disabled={!totalPages}>Whole book · may include spoilers</option>
        </select>
      </label>
      {!result && !error && !searching && (
        <button type="button" className="study-example" onClick={() => { setQuery(book.study.query); search(book.study.query) }}>
          Try “{book.study.query}” <ArrowRight size={13} aria-hidden="true" />
        </button>
      )}
      {searching && <p className="study-search-status" role="status">Looking for passages…</p>}
      {error && <p className="study-search-status" role="alert">{error}</p>}
      {result && (
        <div className="study-results">
          <p className="study-result-caption" role="status">
            {visible.length ? `${visible.length} ${visible.length === 1 ? 'match' : 'matches'}` : 'No matches'}
            {' · '}Through page {Math.min(result.through_page, throughPage)}
          </p>
          {!visible.length && <p className="study-panel-lede">Try another term or continue reading to include more pages.</p>}
          {visible.map((passage) => {
            const saved = entries[passage.page]?.quote === passage.excerpt
            return (
              <article key={passage.page} className="study-result">
                <span className="study-page-tag">Page {passage.page}</span>
                <blockquote><HighlightedExcerpt excerpt={passage.excerpt} query={result.query} /></blockquote>
                <div className="study-result-actions">
                  {ready ? (
                    <button type="button" className="study-text-button" onClick={() => onOpen(passage.page)}>
                      Open page {passage.page} <ArrowRight size={14} />
                    </button>
                  ) : (
                    <a className="study-text-button" href={`${book.pdf}#page=${passage.page}`} target="_blank" rel="noreferrer">
                      Open page {passage.page} <ArrowRight size={14} />
                    </a>
                  )}
                  <button type="button" className="study-text-button" onClick={() => onSave(passage)}
                    disabled={saved} aria-label={saved ? `Passage from page ${passage.page} saved` : `Save passage from page ${passage.page}`}>
                    <Bookmark size={14} fill={saved ? 'currentColor' : 'none'} /> {saved ? 'Saved' : 'Save'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}

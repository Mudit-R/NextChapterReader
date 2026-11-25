import { ArrowRight, Bookmark, Download, Trash2 } from 'lucide-react'

export default function StudyNotebook({ page, entries, onChange, onRemove, onOpen, onExport, durable }) {
  const saved = Object.entries(entries)
    .filter(([, entry]) => entry.bookmarked || entry.quote || entry.note?.trim())
    .sort(([a], [b]) => Number(a) - Number(b))

  return (
    <section className="study-panel-content" aria-label="Reading notebook">
      <div className="study-notebook-heading">
        <div>
          <h2>Your notebook</h2>
          <p className="study-panel-lede">{durable ? 'Saved in this browser.' : 'Browser storage is unavailable. Export to keep your notes.'}</p>
        </div>
        <button type="button" className="study-icon-button" onClick={onExport} disabled={!saved.length}
          title="Export notebook as Markdown" aria-label="Export notebook as Markdown">
          <Download size={17} />
        </button>
      </div>
      <label className="study-note-field">
        <span>Notes on page {page}</span>
        <textarea value={entries[page]?.note || ''} maxLength={2000} rows={4}
          placeholder="Add a thought, question, or connection…"
          onChange={(event) => onChange(page, { note: event.target.value })} />
      </label>
      {saved.length === 0 && (
        <p className="study-search-status">Bookmark a page, save a passage, or write a note to start your notebook.</p>
      )}
      <ul className="study-notebook-list">
        {saved.map(([savedPage, entry]) => (
          <li key={savedPage} className="study-result">
            <div className="study-notebook-item-heading">
              <span className="study-page-tag">
                {entry.bookmarked && <Bookmark size={12} fill="currentColor" aria-label="Bookmarked" />} Page {savedPage}
              </span>
              <button type="button" className="study-icon-button" onClick={() => onRemove(Number(savedPage))}
                title={`Remove page ${savedPage} from notebook`} aria-label={`Remove page ${savedPage} from notebook`}>
                <Trash2 size={14} />
              </button>
            </div>
            {entry.quote && <blockquote>{entry.quote}</blockquote>}
            {entry.note && <p className="study-note-text">{entry.note}</p>}
            <button type="button" className="study-text-button" onClick={() => onOpen(Number(savedPage))}>
              Open page {savedPage} <ArrowRight size={14} />
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

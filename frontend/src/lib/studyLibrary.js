const configuredBase = import.meta.env?.VITE_STUDY_API_URL || (
  import.meta.env?.DEV ? 'http://127.0.0.1:8001' : 'https://nextchapter-ai-demo.onrender.com'
)
export const studyApiBase = configuredBase.replace(/\/+$/, '')
export const studyMcpUrl = `${studyApiBase}/mcp`

export async function searchStudyPassages({ bookId, query, throughPage, signal }) {
  const response = await fetch(`${studyApiBase}/api/study/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ book_id: bookId, query, through_page: throughPage }),
    signal,
  })
  if (!response.ok) throw new Error('Passage search is temporarily unavailable.')
  return response.json()
}

export function parsePage(value) {
  if (typeof value !== 'string' || !/^\d{1,4}$/.test(value)) return null
  return Number(value) > 0 ? Number(value) : null
}

function storedPage(value) {
  return Number.isSafeInteger(value) && value >= 1 && value <= 9999
}

export function loadStudyNotebook(slug) {
  try {
    const value = JSON.parse(localStorage.getItem(`nextchapter:study:${slug}`) || 'null')
    if (!value || value.version !== 1) return { page: null, entries: {} }
    const entries = {}
    for (const [page, entry] of Object.entries(value.entries || {})) {
      if (!parsePage(page) || !entry || typeof entry !== 'object') continue
      const note = typeof entry.note === 'string' ? entry.note.slice(0, 2000) : ''
      const quote = typeof entry.quote === 'string' ? entry.quote.slice(0, 400) : ''
      const bookmarked = entry.bookmarked === true
      if (note || quote || bookmarked) entries[page] = { note, quote, bookmarked }
    }
    return { page: storedPage(value.page) ? value.page : null, entries }
  } catch {
    return { page: null, entries: {} }
  }
}

export function saveStudyNotebook(slug, notebook) {
  try {
    localStorage.setItem(`nextchapter:study:${slug}`, JSON.stringify({ ...notebook, version: 1 }))
    return true
  } catch {
    return false
  }
}

const lastReadKey = 'nextchapter:study:last-read'

export function markStudyBookOpened(slug) {
  try {
    localStorage.setItem(lastReadKey, slug)
  } catch {
    // The reader still works when browser storage is unavailable.
  }
}

export function loadLastStudyBook(books) {
  try {
    const slug = localStorage.getItem(lastReadKey)
    const book = books.find((item) => item.slug === slug)
    if (!book) return null
    const { page } = loadStudyNotebook(book.slug)
    return page ? { book, page } : null
  } catch {
    return null
  }
}

export function notebookMarkdown(book, entries, readerUrl) {
  const sections = Object.entries(entries).sort(([a], [b]) => Number(a) - Number(b))
  return [
    `# ${book.title}`,
    `Reading notebook · ${book.author}`,
    ...sections.map(([page, entry]) => [
      `## [Page ${page}](${readerUrl}?page=${page})`,
      entry.bookmarked ? 'Bookmarked' : '',
      entry.quote ? entry.quote.split(/\r?\n/).map((line) => `> ${line}`).join('\n') : '',
      entry.note?.trim() || '',
    ].filter(Boolean).join('\n\n')),
  ].join('\n\n') + '\n'
}

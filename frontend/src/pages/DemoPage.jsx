import { lazy, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowRight, BookOpen, Cable, Check, Copy, Search, ShieldCheck } from 'lucide-react'
import { loadLastStudyBook, studyMcpUrl } from '../lib/studyLibrary'
import './demo.css'

const StudyReader = lazy(() => import('../components/StudyReader'))

const sampleBooks = [
  {
    slug: 'alice', title: "Alice's Adventures in Wonderland", author: 'Lewis Carroll', year: 1865,
    genre: 'Fantasy', pdf: '/pdfs/alices-adventures-in-wonderland.pdf', cover: 'alice',
    description: 'A curious girl follows a white rabbit into a world governed by playful, improbable rules.',
    study: { openingPage: 4, query: 'white rabbit' },
  },
  {
    slug: 'gatsby', title: 'The Great Gatsby', author: 'F. Scott Fitzgerald', year: 1925,
    genre: 'Literary fiction', pdf: '/pdfs/the-great-gatsby.pdf', cover: 'gatsby',
    description: 'A summer on Long Island becomes a study of ambition, reinvention, and the American dream.',
  },
  {
    slug: 'frankenstein', title: 'Frankenstein', author: 'Mary Shelley', year: 1818,
    genre: 'Gothic fiction', pdf: '/pdfs/frankenstein.pdf', cover: 'frankenstein',
    description: 'A scientist creates life and confronts the consequences of abandoning his creation.',
    study: { openingPage: 2, query: 'sister' },
  },
  {
    slug: 'dracula', title: 'Dracula', author: 'Bram Stoker', year: 1897,
    genre: 'Gothic fiction', pdf: '/pdfs/dracula.pdf', cover: 'dracula',
    description: 'Letters and journal entries trace a group of friends facing a mysterious visitor from Transylvania.',
  },
  {
    slug: 'time-machine', title: 'The Time Machine', author: 'H. G. Wells', year: 1895,
    genre: 'Science fiction', pdf: '/pdfs/the-time-machine.pdf', cover: 'time',
    description: 'An inventor travels far into the future and finds humanity changed beyond recognition.',
    study: { openingPage: 3, query: 'time traveller' },
  },
  {
    slug: 'pride-and-prejudice', title: 'Pride and Prejudice', author: 'Jane Austen', year: 1813,
    genre: 'Romance', pdf: '/pdfs/pride-and-prejudice.pdf', cover: 'pride',
    description: 'Elizabeth Bennet navigates family, first impressions, and the social expectations of her time.',
  },
  {
    slug: 'metamorphosis', title: 'The Metamorphosis', author: 'Franz Kafka', year: 1915,
    genre: 'Novella', pdf: '/pdfs/the-metamorphosis.pdf', cover: 'metamorphosis',
    description: 'Gregor Samsa wakes to find himself transformed, and his family must reckon with a new reality.',
  },
]

function PreviewHeader() {
  return (
    <header className="demo-header">
      <Link to="/" className="demo-brand" aria-label="NextChapter home">
        <span className="demo-brand-mark"><BookOpen size={18} strokeWidth={1.7} /></span>
        <span>NextChapter</span>
      </Link>
      <div className="demo-header-actions">
        <span className="demo-state"><span /> Guest library</span>
        <Link to="/sign-in" className="demo-signin">Sign in <ArrowRight size={15} /></Link>
      </div>
    </header>
  )
}

function SampleCover({ book, compact = false }) {
  return (
    <div className={`sample-cover cover-${book.cover}${compact ? ' sample-cover-compact' : ''}`} aria-hidden="true">
      <span className="cover-kicker">A classic</span>
      <span className="cover-title">{book.title}</span>
      <span className="cover-rule" />
      <span className="cover-author">{book.author}</span>
    </div>
  )
}

function ConnectStudyTools() {
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState(false)

  async function copyEndpoint() {
    try {
      await navigator.clipboard.writeText(studyMcpUrl)
      setCopied(true)
      setError(false)
    } catch {
      setError(true)
    }
  }

  return (
    <details className="study-connector">
      <summary><Cable size={19} /> Connect an AI client <span>MCP</span></summary>
      <div>
        <p>Search these editions from an MCP client. Give it your current PDF page for page-limited results and links back to the reader.</p>
        <label className="study-connector-url">
          <span className="sr-only">NextChapter MCP endpoint</span>
          <input readOnly value={studyMcpUrl} onFocus={(event) => event.target.select()} />
          <button type="button" onClick={copyEndpoint}>{copied ? <Check size={15} /> : <Copy size={15} />}{copied ? 'Copied' : 'Copy URL'}</button>
        </label>
        {error && <p role="status">Select the URL above to copy it manually.</p>}
      </div>
    </details>
  )
}

function SampleShelf() {
  const [query, setQuery] = useState('')
  const [lastRead] = useState(() => loadLastStudyBook(sampleBooks))
  const filteredBooks = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    if (!normalized) return sampleBooks
    return sampleBooks.filter((book) => `${book.title} ${book.author} ${book.genre} ${book.year}`.toLowerCase().includes(normalized))
  }, [query])

  return (
    <main className="demo-main">
      <div className="demo-breadcrumb"><Link to="/">Home</Link><span>/</span><span>Study shelf</span></div>
      <section className="demo-intro">
        <div>
          <h1>Find your next chapter.</h1>
          <p className="demo-lede">Read a classic, find a passage, and keep your own notes as you go. No account needed.</p>
        </div>
        <div className="demo-preview-note"><ShieldCheck size={19} /><span>Bookmarks, notes, and your place in each book are saved in this browser.</span></div>
      </section>

      {lastRead && (
        <section className="demo-resume" aria-labelledby="continue-reading">
          <span className="demo-resume-icon"><BookOpen size={20} aria-hidden="true" /></span>
          <div>
            <h2 id="continue-reading">Continue reading</h2>
            <p>{lastRead.book.title} <span>· Page {lastRead.page}</span></p>
          </div>
          <Link to={'/demo/read/' + lastRead.book.slug + '?page=' + lastRead.page}>
            Resume book <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </section>
      )}

      <section className="demo-catalog" aria-labelledby="catalog-heading">
        <div className="demo-catalog-top">
          <div>
            <h2 id="catalog-heading">The study shelf</h2>
          </div>
          <label className="demo-search">
            <Search size={17} aria-hidden="true" />
            <span className="sr-only">Search sample books</span>
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search title, author, genre" />
            {query && <button type="button" onClick={() => setQuery('')} aria-label="Clear search">×</button>}
          </label>
        </div>

        {filteredBooks.length ? (
          <div className="demo-book-grid">
            {filteredBooks.map((book, index) => (
              <article className="demo-book-card" key={book.slug} style={{ '--card-index': index }}>
                <Link to={`/demo/read/${book.slug}`} className="demo-cover-link" aria-label={`Read sample: ${book.title}`}>
                  <SampleCover book={book} />
                  <span className="demo-read-overlay"><BookOpen size={17} /> Read sample</span>
                </Link>
                <div className="demo-book-meta">
                  <span className="demo-genre">{book.genre}<span> · </span>{book.year}</span>
                  <h3><Link to={`/demo/read/${book.slug}`}>{book.title}</Link></h3>
                  <p className="demo-author">{book.author}</p>
                  <p className="demo-description">{book.description}</p>
                  <Link to={`/demo/read/${book.slug}`} className="demo-card-link">{book.study ? 'Read and search' : 'Open reader'} <ArrowRight size={15} /></Link>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="demo-empty"><Search size={22} /><p>No sample books match “{query}”.</p><button onClick={() => setQuery('')}>Clear search</button></div>
        )}
      </section>

      <ConnectStudyTools />
      <section className="demo-account-callout">
        <div className="demo-account-icon"><Check size={19} /></div>
        <div><h2>Want your own shelf?</h2><p>Sign in to use your personal library and account features.</p></div>
        <Link to="/sign-in">Go to sign in <ArrowRight size={15} /></Link>
      </section>
      <p className="demo-legal-note">Sample editions are provided for reading and study. Copyright status may vary by jurisdiction.</p>
    </main>
  )
}

export default function DemoPage() {
  const { slug } = useParams()
  const book = sampleBooks.find((sample) => sample.slug === slug)
  return (
    <div className="demo-page">
      <PreviewHeader />
      {slug && book ? <StudyReader key={book.slug} book={book} /> : slug ? (
        <main className="demo-not-found"><p className="demo-eyebrow">Sample not found</p><h1>That title is not on this shelf.</h1><Link to="/demo" className="demo-card-link">Back to sample library <ArrowRight size={15} /></Link></main>
      ) : <SampleShelf />}
      <footer className="demo-footer"><span>NextChapter</span><span>Guest study library</span><Link to="/sign-in">Sign in</Link></footer>
    </div>
  )
}

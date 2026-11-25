import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut } from 'lucide-react'
import usePdfRenderer from '../pdf/usePdfRenderer'

export default forwardRef(function PdfViewer({
  pdfSource,
  initialPage = 1,
  onPageChange,
  onDocumentReady,
  onLoadStatusChange,
  className = '',
}, ref) {
  const [status, setStatus] = useState('loading')
  const [pageInput, setPageInput] = useState(String(initialPage))
  const [reload, setReload] = useState(0)
  const { loadPdf, currentPage, totalPages, zoom, setZoom, navigateToPage, containerRef } = usePdfRenderer({
    initialPage,
    onPageChange,
    lruLimit: 4,
  })

  // Renderer callbacks change with scroll and zoom. A source load follows the
  // document, not the identity of a renderer callback.
  const loader = useRef(loadPdf)
  loader.current = loadPdf

  useEffect(() => {
    let active = true
    setStatus('loading')
    onLoadStatusChange?.('loading')
    loader.current(pdfSource).then((pages) => {
      if (!active) return
      setStatus('ready')
      onDocumentReady?.(Math.min(initialPage, pages), pages)
      onLoadStatusChange?.('ready')
    }).catch(() => {
      if (!active) return
      setStatus('error')
      onLoadStatusChange?.('error')
    })
    return () => { active = false }
  }, [pdfSource, initialPage, onDocumentReady, onLoadStatusChange, reload])

  useEffect(() => setPageInput(String(currentPage)), [currentPage])

  function goToPage(value) {
    if (!totalPages || !Number.isSafeInteger(value)) return
    const page = Math.min(totalPages, Math.max(1, value))
    navigateToPage(page, 'instant')
    setPageInput(String(page))
  }

  useImperativeHandle(ref, () => ({ goToPage }))

  return (
    <div className={`pdf-viewer-root ${className}`}>
      <div className="study-pdf-toolbar">
        <div className="study-pdf-pagination">
          <button type="button" className="study-icon-button" title="Previous page" aria-label="Previous page"
            onClick={() => goToPage(currentPage - 1)} disabled={status !== 'ready' || currentPage <= 1}>
            <ChevronLeft size={17} />
          </button>
          <form onSubmit={(event) => { event.preventDefault(); goToPage(Number(pageInput)) }}>
            <input aria-label="Go to PDF page" type="number" inputMode="numeric" min="1"
              max={totalPages || undefined} value={pageInput}
              onChange={(event) => setPageInput(event.target.value)} required disabled={status !== 'ready'} />
            <span aria-label={`of ${totalPages || 'unknown'} pages`}>/ {totalPages || '—'}</span>
          </form>
          <button type="button" className="study-icon-button" title="Next page" aria-label="Next page"
            onClick={() => goToPage(currentPage + 1)} disabled={status !== 'ready' || currentPage >= totalPages}>
            <ChevronRight size={17} />
          </button>
        </div>
        <div className="study-pdf-zoom">
          <button type="button" className="study-icon-button" title="Zoom out" aria-label="Zoom out"
            onClick={() => setZoom((value) => value - 10)} disabled={status !== 'ready' || zoom <= 50}>
            <ZoomOut size={16} />
          </button>
          <button type="button" className="study-zoom-value" title="Reset zoom" aria-label={`Reset zoom from ${zoom}%`}
            onClick={() => setZoom(150)} disabled={status !== 'ready'}>{zoom}%</button>
          <button type="button" className="study-icon-button" title="Zoom in" aria-label="Zoom in"
            onClick={() => setZoom((value) => value + 10)} disabled={status !== 'ready' || zoom >= 200}>
            <ZoomIn size={16} />
          </button>
        </div>
      </div>
      {status === 'loading' && <p className="study-pdf-message" role="status">Opening PDF…</p>}
      {status === 'error' && (
        <div className="study-pdf-message" role="alert">
          <p>The PDF couldn’t open in this viewer.</p>
          <button type="button" className="study-secondary-button" onClick={() => setReload((value) => value + 1)}>
            Retry PDF
          </button>
        </div>
      )}
      <div
        ref={containerRef}
        className="pdf-scroll-container"
        tabIndex={0}
        aria-label="Pages in the PDF"
        aria-busy={status === 'loading'}
      />
    </div>
  )
})

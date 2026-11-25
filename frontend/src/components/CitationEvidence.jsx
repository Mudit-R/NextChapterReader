import React from 'react';
import { prepareCitationEvidence } from '../lib/citationEvidence.js';
import './CitationEvidence.css';

export default function CitationEvidence({ citations, bookId, totalPages, retrievalMethod, onNavigate }) {
  const evidence = prepareCitationEvidence(citations, bookId, totalPages);

  if (!evidence.length) {
    if (retrievalMethod === 'insufficient_evidence') return null;
    return <p className="citation-evidence-empty">No page evidence available for this answer.</p>;
  }

  return (
    <details className="citation-evidence">
      <summary>Evidence ({evidence.length})</summary>
      <ul>
        {evidence.map(({ key, page, excerpt, sourceLabel, canNavigate }) => (
          <li key={key}>
            <p className="citation-evidence-source">Page {page} · {sourceLabel}</p>
            <blockquote>{excerpt}</blockquote>
            {canNavigate && typeof onNavigate === 'function' && (
              <button type="button" onClick={() => onNavigate(page)}>
                Go to page {page}
              </button>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}

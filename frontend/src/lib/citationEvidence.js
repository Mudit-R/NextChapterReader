const SOURCE_LABELS = {
  indexed_passage: 'Indexed passage',
  reader_page: 'Reader page text',
};

export function prepareCitationEvidence(citations, bookId, totalPages) {
  if (!Array.isArray(citations)) return [];

  const evidence = new Map();

  for (const citation of citations) {
    const page = citation?.page_number;
    const excerpt = typeof citation?.text_excerpt === 'string' ? citation.text_excerpt.trim() : '';
    if (!Number.isSafeInteger(page) || page < 1 || !excerpt) continue;

    const citedBook = citation.book_id;
    if (citedBook != null && (typeof citedBook !== 'string' || citedBook !== bookId)) continue;

    const recognizedSource = typeof citation.source === 'string' && Object.hasOwn(SOURCE_LABELS, citation.source);
    const sourceLabel = recognizedSource ? SOURCE_LABELS[citation.source] : 'Unverified source';
    const canNavigate = Boolean(bookId && citedBook === bookId && recognizedSource &&
      Number.isSafeInteger(totalPages) && page <= totalPages);
    const key = JSON.stringify([page, sourceLabel, excerpt]);
    if (!evidence.has(key) || canNavigate) {
      evidence.set(key, { key, page, excerpt, sourceLabel, canNavigate });
    }
  }

  return Array.from(evidence.values());
}

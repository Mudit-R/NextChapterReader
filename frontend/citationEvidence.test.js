import assert from 'node:assert/strict';
import { test } from 'node:test';
import { prepareCitationEvidence } from './src/lib/citationEvidence.js';

function citation(overrides = {}) {
  return {
    book_id: 'edition-a',
    page_number: 4,
    text_excerpt: '  The tide gauge recorded four feet.  ',
    source: 'indexed_passage',
    ...overrides,
  };
}

test('preserves indexed and reader page quotes with valid navigation', () => {
  const results = prepareCitationEvidence(
    [citation(), citation({ page_number: 6, source: 'reader_page' })],
    'edition-a',
    10,
  );

  assert.deepEqual(
    results.map(({ page, excerpt, sourceLabel, canNavigate }) => [page, excerpt, sourceLabel, canNavigate]),
    [
      [4, 'The tide gauge recorded four feet.', 'Indexed passage', true],
      [6, 'The tide gauge recorded four feet.', 'Reader page text', true],
    ],
  );
});

test('hides foreign and malformed evidence and removes repeated quotes', () => {
  const results = prepareCitationEvidence(
    [
      citation(),
      citation(),
      citation({ book_id: 'edition-b' }),
      citation({ book_id: 7 }),
      citation({ page_number: '4' }),
      citation({ page_number: 1.5 }),
      citation({ page_number: 0 }),
      citation({ text_excerpt: ' ' }),
      null,
    ],
    'edition-a',
    10,
  );

  assert.equal(results.length, 1);
  assert.equal(results[0].page, 4);
});

test('keeps legacy and out-of-range excerpts readable without page jumps', () => {
  const results = prepareCitationEvidence(
    [
      citation({ book_id: undefined, source: undefined }),
      citation({ source: '__proto__' }),
      citation({ source: { toString: null } }),
      citation({ book_id: undefined }),
      citation({ page_number: 11 }),
    ],
    'edition-a',
    10,
  );

  assert.deepEqual(results.map(({ canNavigate }) => canNavigate), [false, false, false]);
  assert.equal(results[0].sourceLabel, 'Unverified source');
  assert.equal(results[0].excerpt, 'The tide gauge recorded four feet.');
  assert.equal(prepareCitationEvidence([citation()], 'edition-a', 0)[0].canNavigate, false);
});

test('handles missing or malformed citation payloads', () => {
  assert.deepEqual(prepareCitationEvidence(null, 'edition-a', 10), []);
  assert.deepEqual(prepareCitationEvidence({ 0: citation() }, 'edition-a', 10), []);
  assert.deepEqual(prepareCitationEvidence([], 'edition-a', 10), []);
});

test('prefers confirmed book provenance when the same quote arrives twice', () => {
  const results = prepareCitationEvidence(
    [citation({ book_id: null }), citation()],
    'edition-a',
    10,
  );
  assert.equal(results.length, 1);
  assert.equal(results[0].canNavigate, true);
});

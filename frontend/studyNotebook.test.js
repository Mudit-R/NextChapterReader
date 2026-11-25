import assert from 'node:assert/strict'
import test from 'node:test'
import { loadStudyNotebook, notebookMarkdown, parsePage, saveStudyNotebook } from './src/lib/studyLibrary.js'

test('validates page links before navigating', () => {
  assert.equal(parsePage('42'), 42)
  for (const value of [null, '0', '4.5', '-3', '4abc', '10000']) {
    assert.equal(parsePage(value), null)
  }
})

test('stores reading progress and entries independently per edition', (t) => {
  const original = Object.getOwnPropertyDescriptor(globalThis, 'localStorage')
  const data = new Map()
  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: { getItem: (key) => data.get(key), setItem: (key, value) => data.set(key, value) },
  })
  t.after(() => {
    if (original) Object.defineProperty(globalThis, 'localStorage', original)
    else delete globalThis.localStorage
  })
  const saved = { page: 4, entries: { 4: { bookmarked: true, note: 'Revisit this passage.', quote: 'A White Rabbit' } } }
  assert.equal(saveStudyNotebook('alice', saved), true)
  assert.deepEqual(loadStudyNotebook('alice'), saved)
  assert.deepEqual(loadStudyNotebook('frankenstein'), { page: null, entries: {} })
  const exported = notebookMarkdown({ title: 'Alice', author: 'Lewis Carroll' }, saved.entries,
    'https://example.test/demo/read/alice')
  assert.match(exported, /\[Page 4\]\(https:\/\/example.test\/demo\/read\/alice\?page=4\)/)
  assert.match(exported, /> A White Rabbit/)
})

import test from 'node:test';
import assert from 'node:assert/strict';
import { readSseJson } from './src/lib/readSseJson.js';

function responseFromChunks(chunks) {
  const encoder = new TextEncoder();
  return new Response(new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  }));
}

test('readSseJson handles CRLF frames split across network chunks', async () => {
  const events = [];
  const response = responseFromChunks([
    'data: {"type":"tok',
    'en","content":"Hello"}\r\n\r',
    '\ndata: {"type":"done","citations":[]}\r\n\r\n',
  ]);

  await readSseJson(response, (event) => events.push(event));
  assert.deepEqual(events, [
    { type: 'token', content: 'Hello' },
    { type: 'done', citations: [] },
  ]);
});

test('readSseJson surfaces malformed server events clearly', async () => {
  const response = responseFromChunks(['data: {not-json}\n\n']);
  await assert.rejects(
    readSseJson(response, () => {}),
    /invalid streamed event/i,
  );
});

test('readSseJson cancels the connection after the application completion event', async () => {
  const received = [];
  let cancelled = false;
  const response = new Response(new ReadableStream({
    start(controller) {
      controller.enqueue(new TextEncoder().encode('data: {"type":"done"}\n\n'));
    },
    cancel() { cancelled = true; },
  }));
  await readSseJson(response, (event) => {
    received.push(event.type);
    return false;
  });
  assert.deepEqual(received, ['done']);
  assert.equal(cancelled, true);
});

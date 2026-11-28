/** Consume JSON Server-Sent Events. Return false from onEvent to stop reading. */
export async function readSseJson(response, onEvent) {
  if (!response?.body?.getReader) {
    throw new Error('This browser could not open the streamed reading response.');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  const dispatch = (frame) => {
    const data = frame
      .split(/\r?\n/)
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart())
      .join('\n');
    if (!data || data === '[DONE]') return;
    let event;
    try {
      event = JSON.parse(data);
    } catch {
      throw new Error('The reading service returned an invalid streamed event.');
    }
    return onEvent(event);
  };

  let reachedEnd = false;
  try {
    while (true) {
      const { value, done } = await reader.read();
      reachedEnd = done;
      buffer += decoder.decode(value, { stream: !done });
      let separator = buffer.search(/\r?\n\r?\n/);
      while (separator !== -1) {
        const frame = buffer.slice(0, separator);
        const delimiter = buffer.slice(separator).match(/^\r?\n\r?\n/)[0];
        buffer = buffer.slice(separator + delimiter.length);
        if (dispatch(frame) === false) return;
        separator = buffer.search(/\r?\n\r?\n/);
      }
      if (done) break;
    }
    if (buffer.trim()) dispatch(buffer);
  } finally {
    if (!reachedEnd) void reader.cancel().catch(() => {});
    reader.releaseLock?.();
  }
}

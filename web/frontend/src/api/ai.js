import { refreshAccessToken } from './client';
import { API_BASE_URL, ENDPOINTS } from '../utils/constants';
import { getAccessToken } from '../utils/storage';

// Uses fetch because axios buffers the whole body, and EventSource cannot POST
// or send an Authorization header. Returns an AbortController to cancel the stream.
export function streamReply(body, { onToken, onDone, onError }) {
  const controller = new AbortController();

  const send = (token) =>
    fetch(`${API_BASE_URL}${ENDPOINTS.AI.STREAM}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify(body),
      signal: controller.signal,
    });

  const handleLine = (line) => {
    if (!line.startsWith('data:')) return false;
    const event = JSON.parse(line.slice(5));
    if (event.error) throw new Error(event.error);
    if (event.done) {
      onDone();
      return true;
    }
    onToken(event.content);
    return false;
  };

  (async () => {
    let finished = false;
    try {
      let response = await send(getAccessToken());
      if (response.status === 401) response = await send(await refreshAccessToken());
      if (!response.ok) throw new Error(`Request failed (${response.status})`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        // A network chunk can end mid-line, so the unfinished tail waits for the next chunk.
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();
        for (const line of lines) finished = handleLine(line) || finished;
      }
      if (buffer) finished = handleLine(buffer) || finished;
      if (!finished) throw new Error('The reply was cut off before it finished.');
    } catch (error) {
      if (error.name !== 'AbortError') onError(error);
    }
  })();

  return controller;
}

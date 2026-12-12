import { useCallback, useRef, useState } from 'react';
import { streamReply } from '../api/ai';

const MAX_HISTORY = 20;

const patchLast = (patch) => (messages) => {
  const last = messages.at(-1);
  return [...messages.slice(0, -1), { ...last, ...patch(last) }];
};

export function useChat() {
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const controllerRef = useRef(null);

  const finish = useCallback((patch = {}) => {
    setMessages(patchLast(() => ({ isStreaming: false, ...patch })));
    setIsStreaming(false);
  }, []);

  const sendMessage = useCallback(
    (prompt) => {
      const history = messages
        .filter((m) => m.content && !m.isError)
        .slice(-MAX_HISTORY)
        .map(({ role, content }) => ({ role, content }));

      const id = Date.now();
      setMessages((prev) => [
        ...prev,
        { id, role: 'user', content: prompt },
        { id: id + 1, role: 'assistant', content: '', isStreaming: true },
      ]);
      setIsStreaming(true);

      controllerRef.current = streamReply(
        { prompt, history },
        {
          onToken: (token) => setMessages(patchLast((last) => ({ content: last.content + token }))),
          onDone: () => finish(),
          onError: (error) => finish({ content: error.message, isError: true }),
        }
      );
    },
    [messages, finish]
  );

  const stopStreaming = useCallback(() => {
    controllerRef.current?.abort();
    finish();
  }, [finish]);

  const clearMessages = useCallback(() => setMessages([]), []);

  return { messages, isStreaming, sendMessage, stopStreaming, clearMessages };
}

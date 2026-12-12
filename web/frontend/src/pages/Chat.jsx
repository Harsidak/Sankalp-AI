import { useEffect, useRef, useState } from 'react';
import PageShell from '../components/layout/PageShell';
import { useChat } from '../hooks/useChat';
import { useDocumentTitle } from '../hooks/useDocumentTitle';

const SUGGESTIONS = [
  'I slept badly and feel behind on everything.',
  'Today went better than I expected.',
  'How can I make my evenings calmer?',
];

export default function Chat() {
  useDocumentTitle('Reflect');
  const { messages, isStreaming, sendMessage, stopStreaming, clearMessages } = useChat();
  const [input, setInput] = useState('');
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages]);

  const send = (text) => {
    const prompt = text.trim();
    if (!prompt || isStreaming) return;
    sendMessage(prompt);
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send(input);
    }
  };

  return (
    <PageShell
      eyebrow="Companion"
      title="Reflect"
      subtitle="Say how the day went and get a short reflection back. It is a companion, not a therapist."
      actions={
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={clearMessages}
          disabled={!messages.length || isStreaming}
        >
          Clear
        </button>
      }
    >
      <section className="panel chat-panel">
        <div className="chat-messages" aria-live="polite">
          {messages.length === 0 ? (
            <div className="chat-empty">
              <p>Start with a sentence about today, or pick one of these.</p>
              <div className="chip-row is-inline">
                {SUGGESTIONS.map((suggestion) => (
                  <button key={suggestion} type="button" className="chip" onClick={() => send(suggestion)}>
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <p
                key={message.id}
                className={`chat-message is-${message.role}${message.isError ? ' is-error' : ''}`}
              >
                {message.content || (message.isStreaming ? '…' : '')}
                {message.isStreaming && <span className="streaming-indicator" />}
              </p>
            ))
          )}
          <div ref={endRef} />
        </div>

        <form
          className="chat-input-area"
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
        >
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Write a message. Enter sends, Shift+Enter adds a line."
            aria-label="Message"
            className="chat-input"
            rows={1}
            maxLength={10000}
            disabled={isStreaming}
          />
          {isStreaming ? (
            <button type="button" onClick={stopStreaming} className="btn btn-outline">
              Stop
            </button>
          ) : (
            <button type="submit" className="btn btn-primary" disabled={!input.trim()}>
              Send
            </button>
          )}
        </form>
      </section>
    </PageShell>
  );
}

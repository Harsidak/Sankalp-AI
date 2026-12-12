import { useEffect } from 'react';

const SITE_NAME = 'SankalpAI';

export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · ${SITE_NAME}` : `${SITE_NAME} — Mood, journal and habit tracker`;
  }, [title]);
}

// Empty by default so requests stay same-origin: Vite proxies /api in development.
// Set VITE_API_BASE_URL when the API lives on another domain.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

const API = '/api/v1';

export const ENDPOINTS = {
  AUTH: {
    REGISTER: `${API}/auth/register`,
    LOGIN: `${API}/auth/login`,
    REFRESH: `${API}/auth/refresh`,
    LOGOUT: `${API}/auth/logout`,
  },
  USERS: {
    ME: `${API}/users/me`,
    PASSWORD: `${API}/users/me/password`,
    EXPORT: `${API}/users/me/export`,
  },
  AI: {
    STREAM: `${API}/ai/stream`,
  },
  CHECKINS: {
    ROOT: `${API}/checkins`,
    TODAY: `${API}/checkins/today`,
    STREAK: `${API}/checkins/streak`,
    ONE: (id) => `${API}/checkins/${id}`,
  },
  JOURNAL: {
    ROOT: `${API}/journal`,
    ONE: (id) => `${API}/journal/${id}`,
  },
  HABITS: {
    ROOT: `${API}/habits`,
    ONE: (id) => `${API}/habits/${id}`,
    LOG: (id) => `${API}/habits/${id}/log`,
  },
  TAGS: {
    ROOT: `${API}/tags`,
    ONE: (id) => `${API}/tags/${id}`,
  },
  DASHBOARD: `${API}/dashboard/summary`,
  INSIGHTS: `${API}/insights/summary`,
};

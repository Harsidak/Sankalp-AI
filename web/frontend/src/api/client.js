import axios from 'axios';
import { API_BASE_URL, ENDPOINTS } from '../utils/constants';
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from '../utils/storage';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
});

client.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Refresh tokens rotate, so two refreshes at once would revoke each other.
// Every caller shares the one request that is already in flight.
let pendingRefresh = null;

export function refreshAccessToken() {
  pendingRefresh ??= axios
    .post(`${API_BASE_URL}${ENDPOINTS.AUTH.REFRESH}`, { refresh_token: getRefreshToken() })
    .then((response) => {
      const { access_token, refresh_token } = response.data.data;
      setTokens(access_token, refresh_token);
      return access_token;
    })
    .catch((error) => {
      clearTokens();
      window.location.href = '/login';
      throw error;
    })
    .finally(() => {
      pendingRefresh = null;
    });
  return pendingRefresh;
}

client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const request = error.config;
    const isAuthCall = [ENDPOINTS.AUTH.LOGIN, ENDPOINTS.AUTH.REFRESH].includes(request.url);
    if (error.response?.status !== 401 || request.retried || isAuthCall || !getRefreshToken()) {
      throw error;
    }
    request.retried = true;
    request.headers.Authorization = `Bearer ${await refreshAccessToken()}`;
    return client(request);
  }
);

export const unwrap = (response) => response.data.data;

export default client;

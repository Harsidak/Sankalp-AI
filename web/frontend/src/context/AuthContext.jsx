import { useCallback, useEffect, useMemo, useState } from 'react';
import { authApi } from '../api/auth';
import { usersApi } from '../api/users';
import { AuthContext } from '../hooks/useAuth';
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from '../utils/storage';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(Boolean(getAccessToken()));

  useEffect(() => {
    if (!getAccessToken()) return;
    usersApi
      .me()
      .then(setUser)
      .catch(clearTokens)
      .finally(() => setIsLoading(false));
  }, []);

  const startSession = useCallback(async ({ access_token, refresh_token }) => {
    setTokens(access_token, refresh_token);
    setUser(await usersApi.me());
  }, []);

  const login = useCallback(
    async (email, password) => startSession(await authApi.login({ email, password })),
    [startSession]
  );

  const signup = useCallback(
    async (email, password, fullName) =>
      startSession(await authApi.register({ email, password, full_name: fullName })),
    [startSession]
  );

  const refreshUser = useCallback(async () => setUser(await usersApi.me()), []);

  const logout = useCallback(async () => {
    // Revoking the refresh token is best effort; the local session ends regardless.
    await authApi.logout(getRefreshToken()).catch(() => {});
    clearTokens();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), isLoading, login, signup, logout, refreshUser }),
    [user, isLoading, login, signup, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

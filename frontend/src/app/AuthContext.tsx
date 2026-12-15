import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { useTheme } from "./ThemeContext";
import {
  demoLoginAccount,
  ensureCsrfToken,
  fetchCurrentUser,
  loginAccount,
  logoutAccount,
  registerAccount,
  setSessionExpiredHandler,
} from "../services/api";
import type { LoginPayload, RegisterPayload, User } from "../types/auth";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  loginUser: (payload: LoginPayload) => Promise<User>;
  registerUser: (payload: RegisterPayload) => Promise<User>;
  demoLoginUser: () => Promise<User>;
  logoutUser: () => Promise<void>;
  refreshUser: () => Promise<User | null>;
  setUser: (user: User | null) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const { setTheme } = useTheme();

  const applyAuthenticatedUser = useCallback(
    (nextUser: User) => {
      setUser(nextUser);
      if (
        nextUser.theme_preference === "light" ||
        nextUser.theme_preference === "dark" ||
        nextUser.theme_preference === "system"
      ) {
        setTheme(nextUser.theme_preference);
      }
    },
    [setTheme]
  );

  useEffect(() => {
    setSessionExpiredHandler(() => {
      setUser(null);
    });
    return () => setSessionExpiredHandler(null);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    ensureCsrfToken().catch(() => {
      // Initialized lazily on first unsafe call if offline during boot
    });
    fetchCurrentUser(controller.signal)
      .then((me) => {
        applyAuthenticatedUser(me);
      })
      .catch(() => {
        setUser(null);
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, [applyAuthenticatedUser]);

  const loginUser = useCallback(
    async (payload: LoginPayload) => {
      const res = await loginAccount(payload);
      applyAuthenticatedUser(res.user);
      return res.user;
    },
    [applyAuthenticatedUser]
  );

  const registerUser = useCallback(
    async (payload: RegisterPayload) => {
      const res = await registerAccount(payload);
      applyAuthenticatedUser(res.user);
      return res.user;
    },
    [applyAuthenticatedUser]
  );

  const demoLoginUser = useCallback(async () => {
    const res = await demoLoginAccount();
    applyAuthenticatedUser(res.user);
    return res.user;
  }, [applyAuthenticatedUser]);

  const logoutUser = useCallback(async () => {
    try {
      await logoutAccount();
    } finally {
      setUser(null);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    try {
      const me = await fetchCurrentUser();
      applyAuthenticatedUser(me);
      return me;
    } catch {
      setUser(null);
      return null;
    }
  }, [applyAuthenticatedUser]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      loginUser,
      registerUser,
      demoLoginUser,
      logoutUser,
      refreshUser,
      setUser,
    }),
    [user, loading, loginUser, registerUser, demoLoginUser, logoutUser, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}

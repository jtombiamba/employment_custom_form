import { create } from "zustand";
import { setAccessToken, getAccessToken } from "../api/client";
import {
  login as apiLogin,
  register as apiRegister,
  logout as apiLogout,
  getMe,
  getSession,
  User,
} from "../api/auth";
import { extractApiError } from "../utils/errors";

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  accessToken: string | null;
  refreshToken: string | null;
  authModalOpen: boolean;
  authView: "login" | "register" | "forgot-password";
  error: string | null;
  isLoading: boolean;

  // Actions
  login: (email: string, password: string) => Promise<void>;
  register: (data: {
    email: string;
    password: string;
    first_name?: string;
    last_name?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
  setUser: (user: User) => void;
  refreshUser: () => Promise<void>;
  setAuthModalOpen: (open: boolean) => void;
  setAuthView: (view: "login" | "register" | "forgot-password") => void;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isAuthenticated: false,
  accessToken: getAccessToken(),
  refreshToken: null,
  authModalOpen: false,
  authView: "login",
  error: null,
  isLoading: false,

  login: async (email: string, password: string) => {
    set({ isLoading: true, error: null });
    try {
      const response = await apiLogin({ email, password });
      setAccessToken(response.access);
      set({
        user: response.user,
        isAuthenticated: true,
        accessToken: response.access,
        refreshToken: response.refresh,
        isLoading: false,
      });
    } catch (err) {
      const error = extractApiError(err);
      set({ error: error.message, isLoading: false });
      throw err;
    }
  },

  register: async (data) => {
    set({ isLoading: true, error: null });
    try {
      await apiRegister(data);
      // Auto-login after registration
      await get().login(data.email, data.password);
    } catch (err) {
      const error = extractApiError(err);
      set({ error: error.message, isLoading: false });
      throw err;
    }
  },

  logout: async () => {
    const { refreshToken: refresh } = get();
    try {
      await apiLogout(refresh ?? undefined);
    } catch {
      // Ignore logout errors
    }
    setAccessToken(null);
    set({
      user: null,
      isAuthenticated: false,
      accessToken: null,
      refreshToken: null,
    });
  },

  checkAuth: async () => {
    const token = getAccessToken();
    if (token) {
      try {
        const user = await getMe();
        set({ user, isAuthenticated: true });
      } catch {
        setAccessToken(null);
        set({ user: null, isAuthenticated: false, accessToken: null });
      }
      return;
    }

    try {
      const session = await getSession();
      setAccessToken(session.access);
      set({
        user: session.user,
        isAuthenticated: true,
        accessToken: session.access,
      });
    } catch {
      set({ isAuthenticated: false, user: null, accessToken: null });
    }
  },

  setUser: (user) => set({ user }),

  refreshUser: async () => {
    try {
      const user = await getMe();
      set({ user });
    } catch {
      // Ignore: keep the current user state on transient refresh errors.
    }
  },

  setAuthModalOpen: (open) => set({ authModalOpen: open }),
  setAuthView: (view) => set({ authView: view }),
  clearError: () => set({ error: null }),
}));

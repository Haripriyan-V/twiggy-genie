"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi, cartApi, getStoredToken, setStoredToken } from "@/lib/api";
import type { Cart, User } from "@/types";

interface AppContextValue {
  user: User | null;
  cart: Cart | null;
  loadingAuth: boolean;
  setUser: React.Dispatch<React.SetStateAction<User | null>>;
  setCart: React.Dispatch<React.SetStateAction<Cart | null>>;
  refreshUser: () => Promise<void>;
  refreshCart: () => Promise<void>;
  logout: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [cart, setCart] = useState<Cart | null>(null);
  const [loadingAuth, setLoadingAuth] = useState(true);

  const refreshCart = useCallback(async () => {
    if (!getStoredToken()) {
      setCart(null);
      return;
    }
    try {
      const c = await cartApi.get();
      setCart(c);
    } catch {
      // ignore if unauthenticated
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const tok = getStoredToken();
    if (!tok) {
      setUser(null);
      setCart(null);
      setLoadingAuth(false);
      return;
    }
    try {
      const u = await authApi.me();
      setUser(u);
      const c = await cartApi.get();
      setCart(c);
    } catch {
      setStoredToken(null);
      setUser(null);
      setCart(null);
    } finally {
      setLoadingAuth(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore network error on logout
    }
    setStoredToken(null);
    setUser(null);
    setCart(null);
  }, []);

  return (
    <AppContext.Provider
      value={{
        user,
        cart,
        loadingAuth,
        setUser,
        setCart,
        refreshUser,
        refreshCart,
        logout,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}

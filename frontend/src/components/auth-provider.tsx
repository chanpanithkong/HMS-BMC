"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { LocaleCode, setGlobalLocale } from "@/lib/i18n";

export interface BranchInfo {
  id: string;
  code: string;
  name_en: string;
  name_km?: string | null;
  business_date: string;
}

export interface PermissionInfo {
  actions: string[];
  scope?: string | null;
  limit_amount?: string | null;
  limit_percent?: string | null;
}

export interface UserProfile {
  id: string;
  hotel_id: string;
  username: string;
  email: string;
  display_name: string;
  phone?: string | null;
  language: string;
  realm: "staff" | "guest";
  totp_enabled: boolean;
  roles: string[];
  permissions: Record<string, PermissionInfo>;
  hotel?: BranchInfo & { base_currency?: string; timezone?: string };
  branches?: BranchInfo[];
}

export type AccentColor = "teal" | "indigo" | "amber" | "slate";
export type TextSize = "sm" | "md" | "lg" | "xl";

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  locale: LocaleCode;
  setLocale: (lang: LocaleCode) => void;
  theme: "light" | "dark";
  setTheme: (t: "light" | "dark") => void;
  accent: AccentColor;
  setAccent: (a: AccentColor) => void;
  textSize: TextSize;
  setTextSize: (s: TextSize) => void;
  activeBranchId: string | null;
  switchBranch: (branchId: string) => Promise<void>;
  can: (module: string, action?: string) => boolean;
  login: (username: string, password: string, totpCode?: string) => Promise<{ mfaRequired?: boolean }>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [locale, setLocaleState] = useState<LocaleCode>("en");
  const [theme, setThemeState] = useState<"light" | "dark">("light");
  const [accent, setAccentState] = useState<AccentColor>("teal");
  const [textSize, setTextSizeState] = useState<TextSize>("md");
  const [activeBranchId, setActiveBranchId] = useState<string | null>(null);

  const setLocale = useCallback((lang: LocaleCode) => {
    setLocaleState(lang);
    setGlobalLocale(lang);
    if (typeof window !== "undefined") {
      localStorage.setItem("hms_locale", lang);
      document.documentElement.lang = lang;
    }
  }, []);

  const setTheme = useCallback((t: "light" | "dark") => {
    setThemeState(t);
    if (typeof window !== "undefined") {
      localStorage.setItem("hms_theme", t);
      document.documentElement.classList.toggle("dark", t === "dark");
    }
  }, []);

  const setAccent = useCallback((a: AccentColor) => {
    setAccentState(a);
    if (typeof window !== "undefined") {
      localStorage.setItem("hms_accent", a);
      document.documentElement.setAttribute("data-accent", a);
    }
  }, []);

  const setTextSize = useCallback((s: TextSize) => {
    setTextSizeState(s);
    if (typeof window !== "undefined") {
      localStorage.setItem("hms_text_size", s);
      document.documentElement.setAttribute("data-text-size", s);
    }
  }, []);

  const refreshMe = useCallback(async () => {
    try {
      const me = await apiFetch<UserProfile>("/auth/me");
      setUser(me);
      if (me.hotel?.id) {
        setActiveBranchId(me.hotel.id);
        localStorage.setItem("hms_hotel_id", me.hotel.id);
      }
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const savedLang = (localStorage.getItem("hms_locale") as LocaleCode) || "en";
      const savedTheme = (localStorage.getItem("hms_theme") as "light" | "dark") || "light";
      const savedAccent = (localStorage.getItem("hms_accent") as AccentColor) || "teal";
      const savedSize = (localStorage.getItem("hms_text_size") as TextSize) || "md";
      setLocale(savedLang);
      setTheme(savedTheme);
      setAccent(savedAccent);
      setTextSize(savedSize);
    }
    refreshMe();
  }, [refreshMe, setAccent, setLocale, setTextSize, setTheme]);

  const switchBranch = useCallback(
    async (branchId: string) => {
      localStorage.setItem("hms_hotel_id", branchId);
      setActiveBranchId(branchId);
      await refreshMe();
    },
    [refreshMe]
  );

  const can = useCallback(
    (module: string, action: string = "view") => {
      if (!user) return false;
      const g = user.permissions[module];
      if (!g) return false;
      return g.actions.includes(action) || g.actions.includes("manage");
    },
    [user]
  );

  const login = useCallback(async (username: string, password: string, totpCode?: string) => {
    const res = await apiFetch<any>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, totp_code: totpCode || null }),
    });
    if (res.mfa_required) {
      return { mfaRequired: true };
    }
    localStorage.setItem("hms_access_token", res.access_token);
    localStorage.setItem("hms_refresh_token", res.refresh_token);
    if (res.user?.hotel_id) {
      localStorage.setItem("hms_hotel_id", res.user.hotel_id);
      setActiveBranchId(res.user.hotel_id);
    }
    await refreshMe();
    return { mfaRequired: false };
  }, [refreshMe]);

  const logout = useCallback(async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // Ignore network errors on sign out
    }
    localStorage.removeItem("hms_access_token");
    localStorage.removeItem("hms_refresh_token");
    localStorage.removeItem("hms_hotel_id");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        locale,
        setLocale,
        theme,
        setTheme,
        accent,
        setAccent,
        textSize,
        setTextSize,
        activeBranchId,
        switchBranch,
        can,
        login,
        logout,
        refreshMe,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

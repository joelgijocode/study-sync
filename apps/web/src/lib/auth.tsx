"use client";

import * as React from "react";
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { API_URL, AUTH_MODE, SUPABASE_ANON_KEY, SUPABASE_URL } from "./config";
import { setTokenGetter } from "./api/client";

type Status = "loading" | "signed-in" | "signed-out";

type SignUpResult = { needsConfirmation: boolean };

interface AuthContextValue {
  status: Status;
  email: string | null;
  mode: typeof AUTH_MODE;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<SignUpResult>;
  signOut: () => Promise<void>;
  requestPasswordReset: (email: string) => Promise<void>;
  updatePassword: (password: string) => Promise<void>;
}

const AuthContext = React.createContext<AuthContextValue | null>(null);
const DEV_KEY = "studysync.dev-session";

let supabase: SupabaseClient | null = null;
function getSupabase(): SupabaseClient {
  if (!supabase) {
    supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
      auth: { persistSession: true, autoRefreshToken: true },
    });
  }
  return supabase;
}

function readDevSession(): { token: string; email: string } | null {
  try {
    const raw = window.localStorage.getItem(DEV_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function devSignIn(email: string): Promise<{ token: string; email: string }> {
  const res = await fetch(`${API_URL}/api/v1/dev/token`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ email }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? "Local sign-in is unavailable. Is the API running?");
  }
  const { access_token } = await res.json();
  const session = { token: access_token as string, email: email.toLowerCase() };
  try {
    window.localStorage.setItem(DEV_KEY, JSON.stringify(session));
  } catch {
    // storage unavailable (private mode); session lasts for this page only
  }
  return session;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = React.useState<Status>("loading");
  const [email, setEmail] = React.useState<string | null>(null);
  const devToken = React.useRef<string | null>(null);

  React.useEffect(() => {
    if (AUTH_MODE === "dev") {
      const s = readDevSession();
      devToken.current = s?.token ?? null;
      setTokenGetter(async () => devToken.current);
      // localStorage is only readable after mount; publish the result asynchronously
      void Promise.resolve().then(() => {
        setEmail(s?.email ?? null);
        setStatus(s ? "signed-in" : "signed-out");
      });
      return;
    }
    const client = getSupabase();
    setTokenGetter(async () => (await client.auth.getSession()).data.session?.access_token ?? null);
    client.auth.getSession().then(({ data }) => {
      setEmail(data.session?.user.email ?? null);
      setStatus(data.session ? "signed-in" : "signed-out");
    });
    const { data: sub } = client.auth.onAuthStateChange((_event, session) => {
      setEmail(session?.user.email ?? null);
      setStatus(session ? "signed-in" : "signed-out");
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const value = React.useMemo<AuthContextValue>(() => ({
    status,
    email,
    mode: AUTH_MODE,
    async signIn(addr, password) {
      if (AUTH_MODE === "dev") {
        const s = await devSignIn(addr);
        devToken.current = s.token;
        setEmail(s.email);
        setStatus("signed-in");
        return;
      }
      const { error } = await getSupabase().auth.signInWithPassword({ email: addr, password });
      if (error) throw new Error(error.message);
    },
    async signUp(addr, password) {
      if (AUTH_MODE === "dev") {
        await value.signIn(addr, password);
        return { needsConfirmation: false };
      }
      const { data, error } = await getSupabase().auth.signUp({
        email: addr,
        password,
        options: { emailRedirectTo: `${window.location.origin}/onboarding` },
      });
      if (error) throw new Error(error.message);
      return { needsConfirmation: !data.session };
    },
    async signOut() {
      if (AUTH_MODE === "dev") {
        try { window.localStorage.removeItem(DEV_KEY); } catch { /* ignore */ }
        devToken.current = null;
      } else {
        await getSupabase().auth.signOut();
      }
      setEmail(null);
      setStatus("signed-out");
    },
    async requestPasswordReset(addr) {
      if (AUTH_MODE === "dev") throw new Error("Password reset needs Supabase. Local sign-in has no passwords.");
      const { error } = await getSupabase().auth.resetPasswordForEmail(addr, {
        redirectTo: `${window.location.origin}/reset-password`,
      });
      if (error) throw new Error(error.message);
    },
    async updatePassword(password) {
      if (AUTH_MODE === "dev") throw new Error("Password reset needs Supabase. Local sign-in has no passwords.");
      const { error } = await getSupabase().auth.updateUser({ password });
      if (error) throw new Error(error.message);
    },
  }), [status, email]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = React.useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

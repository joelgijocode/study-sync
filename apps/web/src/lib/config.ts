export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

/** Supabase when configured; otherwise the API's local development sign-in. */
export const AUTH_MODE: "supabase" | "dev" = SUPABASE_URL && SUPABASE_ANON_KEY ? "supabase" : "dev";

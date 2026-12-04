"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { MailCheck } from "lucide-react";
import { Logo } from "@/components/app/logo";
import { Button } from "@/components/ui/button";
import { Card, Field, Input } from "@/components/ui/primitives";
import { useAuth } from "@/lib/auth";

export function AuthForm({ mode }: { mode: "sign-in" | "sign-up" }) {
  const auth = useAuth();
  const router = useRouter();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [pending, setPending] = React.useState(false);
  const [checkEmail, setCheckEmail] = React.useState(false);
  const dev = auth.mode === "dev";

  React.useEffect(() => {
    if (auth.status === "signed-in") router.replace("/dashboard");
  }, [auth.status, router]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!dev && password.length < 8) {
      setError("Use at least 8 characters for your password.");
      return;
    }
    setPending(true);
    try {
      if (mode === "sign-in") {
        await auth.signIn(email.trim(), password);
      } else {
        const { needsConfirmation } = await auth.signUp(email.trim(), password);
        if (needsConfirmation) setCheckEmail(true);
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-dvh flex-col items-center justify-center bg-bg px-4 py-12">
      <Logo className="mb-8" />
      <Card className="w-full max-w-sm p-6">
        {checkEmail ? (
          <div className="text-center">
            <MailCheck className="mx-auto size-8 text-accent" />
            <h1 className="mt-4 text-lg font-semibold">Check your email</h1>
            <p className="mt-2 text-sm text-fg-muted">
              We sent a confirmation link to <span className="font-medium text-fg">{email}</span>. Open it to finish creating your account.
            </p>
          </div>
        ) : (
          <>
            <h1 className="text-lg font-semibold">{mode === "sign-in" ? "Welcome back" : "Create your account"}</h1>
            <p className="mt-1 text-sm text-fg-subtle">
              {mode === "sign-in" ? "Sign in to see your matches and groups." : "Use your university email so classmates can find you."}
            </p>
            {dev && (
              <p className="mt-4 rounded-[var(--radius-control)] border border-amber-200 bg-warning-soft px-3 py-2 text-xs text-amber-800">
                Local development sign-in: no password needed. Connect Supabase to enable real accounts.
              </p>
            )}
            <form onSubmit={submit} className="mt-5 space-y-4" noValidate>
              <Field label="Email" htmlFor="email">
                <Input id="email" type="email" autoComplete="email" required value={email}
                  onChange={(e) => setEmail(e.target.value)} placeholder="you@uw.edu" />
              </Field>
              {!dev && (
                <Field label="Password" htmlFor="password" hint={mode === "sign-up" ? "At least 8 characters." : undefined}>
                  <Input id="password" type="password" required value={password}
                    autoComplete={mode === "sign-in" ? "current-password" : "new-password"}
                    onChange={(e) => setPassword(e.target.value)} />
                </Field>
              )}
              {error && <p className="text-sm text-danger" role="alert">{error}</p>}
              <Button type="submit" className="w-full" loading={pending} disabled={!email}>
                {mode === "sign-in" ? "Sign in" : "Create account"}
              </Button>
              {mode === "sign-in" && !dev && (
                <p className="text-center text-sm">
                  <Link href="/forgot-password" className="text-fg-muted hover:text-fg hover:underline">Forgot password?</Link>
                </p>
              )}
              {mode === "sign-up" && (
                <p className="text-center text-xs text-fg-subtle">
                  By creating an account you agree to the{" "}
                  <Link href="/terms" className="underline hover:text-fg">Terms</Link> and{" "}
                  <Link href="/privacy" className="underline hover:text-fg">Privacy Policy</Link>.
                </p>
              )}
            </form>
          </>
        )}
      </Card>
      <p className="mt-6 text-sm text-fg-subtle">
        {mode === "sign-in" ? "New to StudySync? " : "Already have an account? "}
        <Link href={mode === "sign-in" ? "/sign-up" : "/sign-in"} className="font-medium text-accent hover:underline">
          {mode === "sign-in" ? "Create an account" : "Sign in"}
        </Link>
      </p>
    </div>
  );
}

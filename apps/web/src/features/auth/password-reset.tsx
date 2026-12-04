"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { KeyRound, MailCheck } from "lucide-react";
import { Logo } from "@/components/app/logo";
import { Button } from "@/components/ui/button";
import { Card, Field, Input } from "@/components/ui/primitives";
import { useAuth } from "@/lib/auth";

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center bg-bg px-4 py-12">
      <Logo className="mb-8" />
      <Card className="w-full max-w-sm p-6">{children}</Card>
      <p className="mt-6 text-sm text-fg-subtle">
        <Link href="/sign-in" className="font-medium text-accent hover:underline">Back to sign in</Link>
      </p>
    </div>
  );
}

export function ForgotPasswordForm() {
  const auth = useAuth();
  const [email, setEmail] = React.useState("");
  const [sent, setSent] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [pending, setPending] = React.useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await auth.requestPasswordReset(email.trim());
      setSent(true);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }

  if (sent) {
    return (
      <Shell>
        <div className="text-center">
          <MailCheck className="mx-auto size-8 text-accent" />
          <h1 className="mt-4 text-lg font-semibold">Check your email</h1>
          <p className="mt-2 text-sm text-fg-muted">
            If an account exists for <span className="font-medium text-fg">{email}</span>, a reset link is on its way.
            It can take a few minutes; check spam too.
          </p>
        </div>
      </Shell>
    );
  }
  return (
    <Shell>
      <h1 className="text-lg font-semibold">Reset your password</h1>
      <p className="mt-1 text-sm text-fg-subtle">Enter your account email and we&apos;ll send you a link.</p>
      <form onSubmit={submit} className="mt-5 space-y-4" noValidate>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} placeholder="you@uw.edu" />
        </Field>
        {error && <p className="text-sm text-danger" role="alert">{error}</p>}
        <Button type="submit" className="w-full" loading={pending} disabled={!email}>Send reset link</Button>
      </form>
    </Shell>
  );
}

export function ResetPasswordForm() {
  const auth = useAuth();
  const router = useRouter();
  const [password, setPassword] = React.useState("");
  const [confirm, setConfirm] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [pending, setPending] = React.useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) return setError("Use at least 8 characters.");
    if (password !== confirm) return setError("The passwords don't match.");
    setPending(true);
    try {
      await auth.updatePassword(password);
      router.replace("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }

  if (auth.status === "loading") {
    return <Shell><p className="text-sm text-fg-muted">Checking your reset link…</p></Shell>;
  }
  if (auth.status === "signed-out") {
    return (
      <Shell>
        <h1 className="text-lg font-semibold">This link has expired</h1>
        <p className="mt-2 text-sm text-fg-muted">Reset links work once and expire after an hour.</p>
        <Button className="mt-5 w-full" onClick={() => router.push("/forgot-password")}>Send a new link</Button>
      </Shell>
    );
  }
  return (
    <Shell>
      <KeyRound className="size-6 text-accent" />
      <h1 className="mt-3 text-lg font-semibold">Choose a new password</h1>
      <form onSubmit={submit} className="mt-5 space-y-4" noValidate>
        <Field label="New password" htmlFor="password" hint="At least 8 characters.">
          <Input id="password" type="password" autoComplete="new-password" value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <Field label="Confirm password" htmlFor="confirm">
          <Input id="confirm" type="password" autoComplete="new-password" value={confirm}
            onChange={(e) => setConfirm(e.target.value)} />
        </Field>
        {error && <p className="text-sm text-danger" role="alert">{error}</p>}
        <Button type="submit" className="w-full" loading={pending} disabled={!password}>Update password</Button>
      </form>
    </Shell>
  );
}

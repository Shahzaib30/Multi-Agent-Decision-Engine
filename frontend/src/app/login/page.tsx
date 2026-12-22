"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    // Nothing to do here if no password is set or the session is still good
    api.session().then((s) => s.signed_in && router.replace("/"), () => {});
  }, [router]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSending(true);
    setError("");
    try {
      await api.signIn(String(new FormData(event.currentTarget).get("password")));
      router.replace("/");
    } catch (e) {
      setError((e as Error).message);
      setSending(false);
    }
  }

  return (
    <form className="ask" onSubmit={signIn}>
      <h1>
        <label htmlFor="password">Enter the password</label>
      </h1>
      <p className="lead">Each decision spends real model credits, so this copy of MADE is locked.</p>
      <input id="password" name="password" type="password" autoComplete="current-password" required autoFocus />
      <button disabled={sending}>{sending ? "Signing in…" : "Sign in"}</button>
      {error && <p className="problem" role="alert">{error}</p>}
    </form>
  );
}

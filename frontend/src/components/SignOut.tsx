"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

// Shown only when this copy needs a password and the visitor is signed in.
export function SignOut() {
  const [show, setShow] = useState(false);
  const path = usePathname();

  useEffect(() => {
    // Asked again on every page change: the header stays mounted across signing in
    api.session().then((s) => setShow(s.required && s.signed_in), () => {});
  }, [path]);

  if (!show) return null;
  return (
    <button onClick={() => api.signOut().then(() => window.location.assign("/login"), () => {})}>Sign out</button>
  );
}

// API client — thin wrapper over fetch. The session cookie travels with every request.
import type { DecisionDetail, DecisionSummary } from "@/types";

const BASE = `${process.env.NEXT_PUBLIC_API_URL}/api/v1`;

async function request<T>(path: string, body?: object): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      credentials: "include",
      ...(body && {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }),
    });
  } catch {
    throw new Error("Can't reach the API. Check that the backend is running.");
  }
  if (res.status === 401 && !path.startsWith("/auth")) {
    window.location.assign("/login");   // the session is missing or has ended
    throw new Error("Sign in to continue.");
  }
  if (!res.ok) {
    const detail = (await res.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : `The API answered with error ${res.status}.`);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const api = {
  submit: (problem: string, context: object, requireApproval: boolean, debate: boolean) =>
    request<{ trace_id: string }>("/decisions/", {
      problem,
      context,
      require_human_approval: requireApproval,
      debate,
    }),
  list: () => request<{ decisions: DecisionSummary[]; total: number }>("/decisions/?limit=50"),
  get: (id: string) => request<DecisionDetail>(`/decisions/${id}`),
  review: (id: string, approved: boolean, notes: string) =>
    request(`/decisions/${id}/review`, { approved, notes }),
  recordOutcome: (id: string, outcome: string) => request(`/decisions/${id}/outcome`, { outcome }),
  session: () => request<{ required: boolean; signed_in: boolean }>("/auth/session"),
  signIn: (password: string) => request("/auth/login", { password }),
  signOut: () => request("/auth/logout", {}),
};

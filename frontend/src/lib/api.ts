// API client — thin wrapper over fetch, always includes auth headers

const BASE = process.env.NEXT_PUBLIC_API_URL;

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) throw new Error(`API error ${res.status}: ${await res.text()}`);
  return res.json();
}

export const api = {
  submitDecision: (body: { problem: string; context?: object }) =>
    request("/api/v1/decisions/", { method: "POST", body: JSON.stringify(body) }),

  getDecision: (traceId: string) =>
    request(`/api/v1/decisions/${traceId}`),

  listDecisions: (limit = 20, offset = 0) =>
    request(`/api/v1/decisions/?limit=${limit}&offset=${offset}`),
};

// One fetch wrapper for both backends. The token lives in sessionStorage so a refresh keeps you signed in.
import type { ApiError } from "@/types/api";

const TOKEN_KEY = "op.session";

export class HttpError extends Error {
  constructor(public status: number, public body: ApiError) {
    super(body.message);
  }
}

export function readSession<T>(): T | null {
  try {
    const raw = sessionStorage.getItem(TOKEN_KEY);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export function writeSession(value: unknown | null): void {
  try {
    if (value) sessionStorage.setItem(TOKEN_KEY, JSON.stringify(value));
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage can be unavailable (private mode); the session then lasts for this tab only */
  }
}

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void): void {
  onUnauthorized = fn;
}

type Query = Record<string, string | number | boolean | undefined | null>;

export async function http<T>(path: string, init: RequestInit & { query?: Query } = {}): Promise<T> {
  const session = readSession<{ access_token: string }>();
  const url = new URL(path, window.location.origin);
  for (const [k, v] of Object.entries(init.query ?? {})) {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, String(v));
  }
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(session ? { Authorization: `Bearer ${session.access_token}` } : {}),
      ...init.headers,
    },
  });
  if (res.status === 401 && session) onUnauthorized();
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as ApiError | null;
    throw new HttpError(res.status, body ?? { code: "http_" + res.status, message: res.statusText || "Request failed" });
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export const json = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

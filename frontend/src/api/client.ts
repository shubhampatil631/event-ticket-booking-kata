import type { ApiErrorBody, User } from "../types/api";

const STORAGE_KEY = "stagepass_auth";
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export interface StoredAuth {
  token: string;
  user: User;
}

export function loadAuth(): StoredAuth | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredAuth;
    if (!parsed.token || !parsed.user) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveAuth(auth: StoredAuth): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
}

export function clearAuth(): void {
  localStorage.removeItem(STORAGE_KEY);
}

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;
  requestId: string;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.code = body.code;
    this.details = body.details;
    this.requestId = body.request_id;
  }
}

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const auth = loadAuth();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (auth?.token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${auth.token}`);
  }

  const response = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let body: ApiErrorBody = {
      code: "HTTP_ERROR",
      message: `Request failed with status ${response.status}`,
      details: null,
      request_id: "",
    };
    try {
      const parsed = (await response.json()) as Partial<ApiErrorBody>;
      if (parsed.message) {
        body = {
          code: parsed.code ?? "HTTP_ERROR",
          message: parsed.message,
          details: parsed.details ?? null,
          request_id: parsed.request_id ?? "",
        };
      }
    } catch {
      // Non-JSON error body; keep fallback message.
    }

    if (response.status === 401 && !path.startsWith("/api/auth/login")) {
      clearAuth();
      unauthorizedHandler?.();
    }
    throw new ApiError(response.status, body);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

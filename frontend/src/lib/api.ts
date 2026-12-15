export interface ApiError {
  message: string;
  status?: number;
  code?: string;
}

export type ApiState<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error"; error: ApiError };

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: ApiError };

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
}

/**
 * Shared client/server fetch wrapper for future API-driven views.
 * Never throws for expected HTTP or network failures; returns a typed ApiResult.
 */
export async function fetchApi<T>(
  path: string,
  init?: RequestInit,
): Promise<ApiResult<T>> {
  const baseUrl = getApiBaseUrl().replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  try {
    const response = await fetch(`${baseUrl}${normalizedPath}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
    });

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: string; message?: string };
        detail = body.detail ?? body.message ?? detail;
      } catch {
        // Ignore non-JSON error bodies and fall back to status message.
      }

      return {
        ok: false,
        error: {
          message: detail,
          status: response.status,
          code: "HTTP_ERROR",
        },
      };
    }

    const data = (await response.json()) as T;
    return { ok: true, data };
  } catch (err) {
    const message =
      err instanceof Error ? err.message : "Unable to reach the StockBridge API.";
    return {
      ok: false,
      error: {
        message,
        code: "NETWORK_ERROR",
      },
    };
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("stockbridge_token");
}

export function setToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem("stockbridge_token", token);
  else window.localStorage.removeItem("stockbridge_token");
}

export async function authenticatedFetch<T>(
  path: string,
  init?: RequestInit,
): Promise<ApiResult<T>> {
  const token = getToken();
  return fetchApi<T>(path, {
    ...init,
    headers: {
      ...init?.headers,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
}

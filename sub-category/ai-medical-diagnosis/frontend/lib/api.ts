/**
 * Single shared API client. Per docs/03-architecture.md, no component may
 * call `fetch` directly against the backend — every request goes through
 * here so auth-header attachment, error-shape parsing, and the base URL are
 * defined in exactly one place.
 *
 * No routes are implemented yet (Phase 5+ adds them one at a time,
 * mirroring docs/05-api-design.md). `apiFetch` itself is the only piece
 * built this pass — it is deliberately generic rather than pre-declaring
 * endpoint functions for routes that don't exist yet.
 */

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    request_id: string;
  };
}

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public requestId: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiFetch<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  // A FormData body (multipart file upload — voice samples) must not get a
  // manually-set Content-Type: the browser needs to add its own boundary
  // parameter, which setting "application/json" here would clobber.
  const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as ApiErrorBody | null;
    throw new ApiError(
      body?.error?.code ?? "UNKNOWN_ERROR",
      body?.error?.message ?? "Request failed.",
      body?.error?.request_id ?? "",
      response.status,
    );
  }

  return response.json() as Promise<T>;
}

/**
 * Same auth/error handling as `apiFetch`, but for a binary response (PDF
 * report download) rather than JSON — `apiFetch` itself can't be reused
 * for this since it unconditionally calls `.json()` on success.
 */
export async function apiFetchBlob(path: string, init?: RequestInit): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as ApiErrorBody | null;
    throw new ApiError(
      body?.error?.code ?? "UNKNOWN_ERROR",
      body?.error?.message ?? "Request failed.",
      body?.error?.request_id ?? "",
      response.status,
    );
  }

  return response.blob();
}

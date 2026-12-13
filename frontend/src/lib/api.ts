export class ApiError extends Error {
  status: number;
  code: string;
  ruleId?: string;
  requestId?: string;
  extra?: Record<string, unknown>;

  constructor(
    status: number,
    code: string,
    message: string,
    ruleId?: string,
    requestId?: string,
    extra?: Record<string, unknown>
  ) {
    super(message);
    this.status = status;
    this.code = code;
    this.ruleId = ruleId;
    this.requestId = requestId;
    this.extra = extra;
  }
}

const API_BASE = "/api/v1";

function getActiveHotelId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("hms_hotel_id");
}

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("hms_access_token");
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit & { idempotencyKey?: string } = {}
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getAccessToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const hotelId = getActiveHotelId();
  if (hotelId && !headers.has("X-Hotel-Id")) {
    headers.set("X-Hotel-Id", hotelId);
  }
  if (options.idempotencyKey) {
    headers.set("Idempotency-Key", options.idempotencyKey);
  }

  let res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (res.status === 401 && path !== "/auth/login" && path !== "/auth/refresh") {
    const refreshTok = typeof window !== "undefined" ? localStorage.getItem("hms_refresh_token") : null;
    if (refreshTok) {
      const refRes = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshTok }),
        credentials: "include",
      });
      if (refRes.ok) {
        const refData = await refRes.json();
        localStorage.setItem("hms_access_token", refData.access_token);
        localStorage.setItem("hms_refresh_token", refData.refresh_token);
        headers.set("Authorization", `Bearer ${refData.access_token}`);
        res = await fetch(`${API_BASE}${path}`, {
          ...options,
          headers,
          credentials: "include",
        });
      }
    }
  }

  if (!res.ok) {
    let body: any = {};
    try {
      body = await res.json();
    } catch {
      body = { detail: res.statusText };
    }
    throw new ApiError(
      res.status,
      body.code || "API_ERROR",
      body.detail || body.message || "Request failed",
      body.rule_id,
      body.request_id,
      body
    );
  }

  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return (await res.json()) as T;
  }
  return (await res.blob()) as unknown as T;
}

export async function downloadFile(
  path: string,
  filename: string,
  options: RequestInit = {}
): Promise<void> {
  const headers = new Headers(options.headers || {});
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const hotelId = getActiveHotelId();
  if (hotelId) headers.set("X-Hotel-Id", hotelId);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Export failed" }));
    throw new ApiError(res.status, err.code || "EXPORT_ERROR", err.detail || "Export failed");
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function formatUsd(amount: string | number | null | undefined): string {
  const num = Number(amount ?? 0);
  return `$${num.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatKhr(amount: string | number | null | undefined): string {
  const num = Math.round(Number(amount ?? 0));
  return `${num.toLocaleString("en-US")} ៛`;
}

export function formatDateDMY(iso: string | null | undefined): string {
  if (!iso) return "—";
  const part = iso.slice(0, 10);
  const segs = part.split("-");
  if (segs.length !== 3) return iso;
  return `${segs[2]}/${segs[1]}/${segs[0]}`;
}

// Gọi API Lambda. URL lấy từ biến môi trường NEXT_PUBLIC_API_URL (đặt trên Vercel / .env.local).

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const TOKEN_KEY = "phongtro_token";

export class ApiLoi extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const token = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY)),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  xoa: () => localStorage.removeItem(TOKEN_KEY),
};

export async function api<T>(path: string, init: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  if (!API_URL) throw new ApiLoi(0, "Chưa cấu hình NEXT_PUBLIC_API_URL");
  const headers: Record<string, string> = { "content-type": "application/json" };
  const t = token.get();
  if (init.auth !== false && t) headers.authorization = `Bearer ${t}`;
  const res = await fetch(API_URL + path, {
    method: init.method || (init.body !== undefined ? "POST" : "GET"),
    headers,
    body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiLoi(res.status, (data as { loi?: string }).loi || `Lỗi ${res.status}`);
  return data as T;
}

/** Tải ảnh lên S3 qua presigned URL, trả về key. */
export async function taiAnh(blob: Blob, path = "/api/upload-url", extra: Record<string, unknown> = {}): Promise<string> {
  const { url, key } = await api<{ url: string; key: string }>(path, {
    body: { content_type: "image/jpeg", ...extra },
    auth: path.startsWith("/api/public") ? false : undefined,
  });
  const put = await fetch(url, { method: "PUT", headers: { "content-type": "image/jpeg" }, body: blob });
  if (!put.ok) throw new ApiLoi(put.status, "Tải ảnh lên thất bại");
  return key;
}

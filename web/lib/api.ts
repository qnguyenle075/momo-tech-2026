// Gọi API Lambda. URL lấy từ biến môi trường NEXT_PUBLIC_API_URL (đặt trên Vercel / .env.local).

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const TOKEN_KEY = "phongtro_token";

export type CanhBao = { ma: string; muc: "loi" | "canh_bao"; thong_diep: string };
export type BanNhap = {
  id: string;
  loai: string;
  payload: Record<string, unknown>;
  mo_ta: string;
  canh_bao: CanhBao[];
  tao_luc: string;
};
export type DongTien = { ma: string; mo_ta: string; so_luong: number; don_gia: number; thanh_tien: number };
export type HoaDon = {
  ma_hd: string;
  token: string;
  ky: string;
  phong: string;
  ten_nguoi_thue: string | null;
  dong: DongTien[];
  tong: number;
  da_thu: number;
  trang_thai: "chua_thu" | "thu_mot_phan" | "da_thu";
};
export type Phong = {
  ma: string;
  so_nguoi: number;
  ten_nguoi_thue: string | null;
  sdt: string | null;
  gia_phong: number | null;
  chi_so: { dien: number | null; nuoc: number | null };
  chi_so_truoc: { dien: number; nuoc: number };
};
export type GiaoDich = {
  id: string;
  nguon: string;
  so_tien: number;
  noi_dung: string;
  thoi_gian: string;
  trang_thai: "da_khop" | "chua_khop";
  ghi_chu: string;
  hoa_don: string[];
};
export type BienLai = {
  id: string;
  ma_hd: string;
  phong: string;
  ky: string;
  anh_key: string;
  doc_duoc: Record<string, unknown>;
  ket_qua: "khop" | "chua_thay_tien_ve" | "khong_doc_duoc";
  luc: string;
};
export type TinNhan = { role: "user" | "assistant"; text: string };
export type State = {
  ky_hien_tai: string;
  nha_tro: { ten: string; demo: boolean; ngan_hang: Record<string, string> | null; bang_gia: Record<string, unknown> | null };
  phong: Phong[];
  ban_nhap: BanNhap[];
  hoa_don: HoaDon[];
  giao_dich: GiaoDich[];
  bien_lai: BienLai[];
  chat: TinNhan[];
  link_hoa_don_goc: string;
};
export type ChatKetQua = {
  tra_loi: string;
  ban_nhap: BanNhap[];
  tool: string[];
  anh: Record<
    string,
    { loai?: string; chi_so?: number | null; so_tien?: number | null; do_tin_cay?: number; can_chup_lai?: boolean; goi_y?: number[]; anh_cat_key?: string }
  >;
};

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

export const vnd = (n: number) => n.toLocaleString("vi-VN") + "đ";
export const tenKy = (ky: string) => `Tháng ${Number(ky.slice(5))}/${ky.slice(0, 4)}`;

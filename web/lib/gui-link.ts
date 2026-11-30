// Link trang hóa đơn cho người thuê (có mã VietQR để quét) và cách gửi đi.

import { tenKy, vnd } from "./format";
import type { HoaDon } from "./types";

/**
 * Lấy theo địa chỉ trang web ĐANG MỞ, không theo cấu hình máy chủ: PUBLIC_WEB_URL trên AWS mà còn là
 * localhost thì link gửi người thuê sẽ chết.
 */
export function linkHoaDon(token: string): string {
  return `${window.location.origin}/hoa-don?t=${token}`;
}

/** Điện thoại: mở bảng chia sẻ (Zalo, Messenger…); máy tính: chép link. Trả "chia_se" | "da_chep". */
export async function guiChoNguoiThue(h: HoaDon): Promise<"chia_se" | "da_chep"> {
  const url = linkHoaDon(h.token);
  const text = `Tiền phòng ${h.phong} ${tenKy(h.ky).toLowerCase()}: ${vnd(h.tong - h.da_thu)}. Bạn mở link để xem chi tiết và quét mã QR chuyển khoản nhé.`;
  if (typeof navigator.share === "function" && window.matchMedia("(pointer: coarse)").matches) {
    try {
      await navigator.share({ title: `Hóa đơn ${h.phong}`, text, url });
      return "chia_se";
    } catch {
      // người dùng đóng bảng chia sẻ → chép link
    }
  }
  await navigator.clipboard.writeText(`${text}\n${url}`);
  return "da_chep";
}

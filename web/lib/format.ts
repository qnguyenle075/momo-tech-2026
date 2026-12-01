// Cách hiển thị tiền và kỳ.

export const vnd = (n: number) => n.toLocaleString("vi-VN") + "đ";
/** "Tháng 11/2026" — đứng đầu câu / làm tiêu đề. */
export const tenKy = (ky: string) => `Tháng ${Number(ky.slice(5))}/${ky.slice(0, 4)}`;
/** Tên hiển thị của một hóa đơn: hóa đơn tháng → "Tháng 11/2026"; hóa đơn riêng → tên khoản (vd "Tiền cọc"). */
export const tenHd = (h: { ky: string; rieng?: boolean; mo_ta?: string | null; nguoi_cu?: boolean; ten_nguoi_thue?: string | null }) =>
  h.rieng && h.mo_ta ? h.mo_ta : h.nguoi_cu ? `${tenKy(h.ky)} (người cũ${h.ten_nguoi_thue ? `: ${h.ten_nguoi_thue}` : ""})` : tenKy(h.ky);
/** "tháng 11/2026" — nằm giữa câu. */
export const kyThuong = (ky: string) => `tháng ${Number(ky.slice(5))}/${ky.slice(0, 4)}`;
/** "2026-10-05 09:00:00" hoặc ISO → "05/10/2026 09:00". Không hiểu được thì trả nguyên văn. */
export function ngayGio(s: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s || "");
  return m ? `${m[3]}/${m[2]}/${m[1]} ${m[4]}:${m[5]}` : s;
}
/** Chi phí AI: "0,04 USD". */
export const usd = (n: number) => `${n.toLocaleString("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;

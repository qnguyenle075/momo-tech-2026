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

const SO = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];

/** Đọc một nhóm 3 chữ số; `du` = không phải nhóm đầu tiên (cần đọc "không trăm", "lẻ"). */
function docBaSo(n: number, du: boolean): string {
  const tram = Math.floor(n / 100);
  const chuc = Math.floor((n % 100) / 10);
  const dv = n % 10;
  const ra: string[] = [];
  if (tram > 0 || du) ra.push(`${SO[tram]} trăm`);
  if (chuc > 1) {
    ra.push(`${SO[chuc]} mươi`);
    if (dv === 1) ra.push("mốt");
    else if (dv === 4) ra.push("tư");
    else if (dv === 5) ra.push("lăm");
    else if (dv > 0) ra.push(SO[dv]);
  } else if (chuc === 1) {
    ra.push("mười");
    if (dv === 5) ra.push("lăm");
    else if (dv > 0) ra.push(SO[dv]);
  } else if (dv > 0) {
    if (tram > 0 || du) ra.push("lẻ");
    ra.push(SO[dv]);
  }
  return ra.join(" ");
}

/** 2500000 → "Hai triệu năm trăm nghìn đồng" (ghi bằng chữ trên hợp đồng). */
export function docTien(n: number): string {
  n = Math.round(Math.abs(n));
  if (n === 0) return "Không đồng";
  const DON_VI = ["", "nghìn", "triệu", "tỷ"];
  const nhom: number[] = [];
  for (let x = n; x > 0; x = Math.floor(x / 1000)) nhom.push(x % 1000);
  const ra: string[] = [];
  for (let i = nhom.length - 1; i >= 0; i--) {
    if (nhom[i] === 0) continue;
    ra.push(`${docBaSo(nhom[i], i < nhom.length - 1)} ${DON_VI[i] ?? ""}`.trim());
  }
  const chu = ra.join(" ");
  return `${chu.charAt(0).toUpperCase()}${chu.slice(1)} đồng`;
}

/** "2026-12-01" → "01/12/2026" */
export const ngayVN = (iso: string) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : "");

// Tạo chuỗi VietQR (chuẩn EMVCo / NAPAS) ngay trong trình duyệt — không phụ thuộc dịch vụ bên ngoài.
// Quét được bằng mọi app ngân hàng / ví hỗ trợ VietQR.

function tlv(id: string, value: string): string {
  return id + String(value.length).padStart(2, "0") + value;
}

/** CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) — theo chuẩn EMVCo. */
export function crc16(s: string): string {
  let crc = 0xffff;
  for (let i = 0; i < s.length; i++) {
    crc ^= s.charCodeAt(i) << 8;
    for (let j = 0; j < 8; j++) crc = crc & 0x8000 ? ((crc << 1) ^ 0x1021) & 0xffff : (crc << 1) & 0xffff;
  }
  return crc.toString(16).toUpperCase().padStart(4, "0");
}

export function chuoiVietQR(o: { bin: string; soTk: string; soTien?: number; noiDung?: string }): string {
  const nguoiNhan = tlv("00", "A000000727") + tlv("01", tlv("00", o.bin) + tlv("01", o.soTk)) + tlv("02", "QRIBFTTA");
  let s = tlv("00", "01") + tlv("01", o.soTien ? "12" : "11") + tlv("38", nguoiNhan) + tlv("53", "704");
  if (o.soTien) s += tlv("54", String(Math.round(o.soTien)));
  s += tlv("58", "VN");
  if (o.noiDung) s += tlv("62", tlv("08", o.noiDung));
  s += "6304";
  return s + crc16(s);
}

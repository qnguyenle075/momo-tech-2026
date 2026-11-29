// Cách hiển thị tiền và kỳ.

export const vnd = (n: number) => n.toLocaleString("vi-VN") + "đ";
export const tenKy = (ky: string) => `Tháng ${Number(ky.slice(5))}/${ky.slice(0, 4)}`;

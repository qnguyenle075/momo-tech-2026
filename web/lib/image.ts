// Thu nhỏ ảnh trước khi tải lên: ảnh điện thoại 4–12 MB → JPEG ~200–400 KB.
// Giảm thời gian tải, giảm token khi mô hình đọc ảnh (tiết kiệm ngân sách 20 USD).

export async function thuNhoAnh(file: File, canhDaiNhat = 1600, chatLuong = 0.85): Promise<Blob> {
  const bitmap = await createImageBitmap(file);
  const tiLe = Math.min(1, canhDaiNhat / Math.max(bitmap.width, bitmap.height));
  const w = Math.round(bitmap.width * tiLe);
  const h = Math.round(bitmap.height * tiLe);
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  canvas.getContext("2d")!.drawImage(bitmap, 0, 0, w, h);
  bitmap.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("Không xử lý được ảnh"))), "image/jpeg", chatLuong),
  );
}

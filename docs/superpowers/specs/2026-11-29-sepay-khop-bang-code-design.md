# Khớp tiền về SePay bằng code, bỏ AI và bỏ biên lai

Ngày: 29/11/2026 · Trạng thái: đã duyệt

## Mục đích
Xác nhận tiền về không cần AI. VietQR đã điền sẵn mã hóa đơn `TRxxxxxx` vào nội dung chuyển khoản, nên code tự khớp được gần hết giao dịch. AI ở bước này chỉ thêm chi phí, độ trễ và rủi ro đoán sai. Biên lai trở nên thừa khi đã có SePay báo tiền về thật.

## Mục tiêu
- Giao dịch có mã hóa đơn: code ghi thu ngay (như hiện nay).
- Nội dung có nhiều mã (trả gộp): code chia tiền lần lượt từ hóa đơn cũ nhất, phần dư ghi chú "trả thừa".
- Giao dịch không có mã: để "Chưa khớp"; chủ trọ tự chọn hóa đơn, hoặc đánh dấu "Không phải tiền phòng".
- Không còn lời gọi AI nào trong luồng tiền về và webhook SePay.
- Bỏ hẳn tính năng biên lai.

## Không làm
- Không đoán hóa đơn khi thiếu mã (không khớp theo tên, số phòng hay số tiền).
- Không sửa prompt đọc đồng hồ trong `app/vision.py` (đã benchmark), dù prompt còn trường của biên lai.
- Không thêm tính năng mới ngoài phạm vi trên.

## Cách làm (đã chọn)
Các phương án đã cân nhắc cho giao dịch thiếu mã:
1. Code gợi ý theo quy tắc (số tiền, tên, số phòng) rồi chủ trọ duyệt.
2. Code tự ghi thu theo quy tắc trên.
3. **Không đoán, chủ trọ khớp tay (đã chọn).** Có QR thì trường hợp thiếu mã rất hiếm; đơn giản và an toàn nhất.

### Backend
- `billing/`: thêm hàm thuần `phan_bo_tien(so_tien, [(ma_hd, con_no), ...]) -> (phan_bo, con_du)`, chia tiền theo thứ tự danh sách, số nguyên VND, có test.
- `service.xu_ly_giao_dich`: lấy mọi mã thuộc nhà trọ này trong nội dung, sắp theo kỳ cũ trước, chia bằng `phan_bo_tien`. Ghi chú trả thiếu/thừa. Giao dịch lưu `hoa_don` (danh sách mã) và `phan_bo`.
- `service.khop_tay(ct, gd_id, [ma_hd])`: chỉ cho giao dịch "chua_khop", dùng chung `phan_bo_tien`. `khop_boi = "chu_tro"`.
- `service.bo_qua_giao_dich(ct, gd_id)`: trạng thái `bo_qua`.
- API mới: `POST /api/giao-dich/{id}/khop` `{ma_hd: [...]}` và `POST /api/giao-dich/{id}/bo-qua`.
- Xóa: `payments.ai_de_xuat_khop`, `service.de_xuat_khop`, `_ap_khop_giao_dich`, loại nháp `khop_giao_dich`. `payments.nhan_tien` không nhận `ai`.
- Xóa biên lai: `/api/public/upload-url`, `/api/public/bien-lai`, `service.ghi_bien_lai`, `bien_lais`, trường `bien_lai` trong `/api/state`.
- Giả lập tiền về (demo): `dung_ma`, `thieu`, `gop` (2 mã), `khong_ma`. Chuẩn hóa tham số phòng (`"3"` → `"P3"`).

### Frontend
- Trang người thuê: bỏ phần gửi biên lai.
- Tab Tiền về: bỏ mục biên lai; giao dịch "Chưa khớp" có nút "Chọn hóa đơn" (chọn trong các hóa đơn còn nợ) và "Bỏ qua"; nút giả lập theo 4 kiểu mới.
- Khung bản nháp: bỏ loại `khop_giao_dich`. Cập nhật kiểu dữ liệu trong `lib/api.ts`.

### Tài liệu
PROJECT.md: mục 5 (D3, D4, D5, D6), mục 6 bước 6, mục 9 (bỏ `doi_soat_bien_lai`, `khop_giao_dich`), mục 11 (README), mục 14 (nhật ký quyết định).

## Ràng buộc
- Mọi phép chia tiền nằm trong `billing/`, có test.
- `cd backend && uv run pytest` và `cd web && npx tsc --noEmit && npx eslint .` phải xanh.
- Deploy: Vercel tự cập nhật; backend cần `bash infra/deploy_agentcore.sh` trong CloudShell.

## Để người làm tự quyết
Bố cục nút "Chọn hóa đơn", câu chữ ghi chú, cách lưu trạng thái `bo_qua` trong giao diện.

## Ảnh hưởng cần báo nhóm
Mất tính năng "cảnh báo biên lai giả" (chủ đề Chống lừa đảo trong slide).

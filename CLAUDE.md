# CLAUDE.md

Đọc **[PROJECT.md](PROJECT.md)** trước khi làm bất cứ việc gì. Đó là tài liệu gốc: luật cuộc thi, nguyên tắc thiết kế, danh sách chức năng, kiến trúc và nhật ký quyết định.

Nhắc nhanh các quy tắc quan trọng nhất:
- AI không tự tính tiền. Mọi phép tính tiền nằm trong `backend/billing/` (hàm thuần, số nguyên VND, có test).
- Mọi thay đổi do AI đề xuất phải là bản nháp chờ chủ trọ duyệt.
- Không commit secret, không dùng dữ liệu cá nhân thật, không dùng dịch vụ AWS tính tiền theo giờ.
- Sau 23:59:59 ngày 03/12/2026: không sửa code, không deploy.

Lệnh thường dùng (chạy trong `backend/`):
- `uv run pytest` — chạy test
- `uv run python scripts/benchmark_models.py --help` — benchmark mô hình Bedrock

# CLAUDE.md

Đọc **[PROJECT.md](PROJECT.md)** trước khi làm bất cứ việc gì, **bắt đầu từ mục 17 (Bàn giao)**: hiện trạng, lỗi đã biết, quy trình deploy và các "bẫy" đã gặp. Các mục còn lại là luật cuộc thi, nguyên tắc thiết kế, chức năng, kiến trúc và nhật ký quyết định.

Nhắc nhanh các quy tắc quan trọng nhất:
- AI không tự tính tiền. Mọi phép tính tiền nằm trong `backend/billing/` (hàm thuần, số nguyên VND, có test).
- Mọi thay đổi do AI đề xuất phải là bản nháp chờ chủ trọ duyệt.
- Đọc ảnh đồng hồ: không gỡ các lớp kiểm tra (2 lần đọc + đối chiếu, kiểm tra với chỉ số kỳ trước, ảnh chưa chắc thì hỏi lại). Mô hình đọc sai mà vẫn tự tin là chuyện đã xảy ra thật.
- Biên lai của người thuê chỉ đọc bằng Amazon Nova, không gửi ra API ngoài.
- Không commit secret, không dùng dữ liệu cá nhân thật, không dùng dịch vụ AWS tính tiền theo giờ.
- Sau 23:59:59 ngày 03/12/2026: không sửa code, không deploy.

Lệnh thường dùng:
- `cd backend && uv run pytest` — chạy test (phải xanh trước khi push)
- `cd web && npx tsc --noEmit && npx eslint .` — kiểm tra frontend
- `cd backend && uv run python scripts/dev_server.py` — API chạy local với AI giả
- Deploy: trong AWS CloudShell, `git pull && bash infra/deploy_agentcore.sh`

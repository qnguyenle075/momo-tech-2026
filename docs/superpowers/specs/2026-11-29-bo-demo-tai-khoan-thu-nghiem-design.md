# Bỏ chế độ demo, thay bằng tài khoản thử nghiệm do đội tạo — thiết kế

Ngày: 29/11/2026 · Trạng thái: đã duyệt

## Vì sao
- Tài khoản demo không có mật khẩu: bấm "Thoát", đổi trình duyệt hay đổi máy là mất đường quay lại nhà trọ cũ (dữ liệu vẫn nằm trong DynamoDB nhưng không ai vào được). Người dùng thấy như "bị reset".
- Đội muốn làm việc trên tài khoản thật: đăng nhập lại là thấy đúng dữ liệu cũ.
- Vẫn phải giữ được trải nghiệm cho giám khảo (luật: hướng dẫn 1 trang phải có "tài khoản dùng thử"; tiêu chí "bấm thử là thấy ngay"), kể cả cảnh tiền về khi SePay thật chưa có.
- Đội cần nhiều tài khoản với dữ liệu sẵn khác nhau (trắng hoặc có dữ liệu) để test nhiều tính năng.

## Mục tiêu
- Bỏ đường tạo nhà trọ demo công khai (nút "Dùng thử ngay", `/api/demo/start`).
- Trang chủ chỉ còn Đăng nhập / Đăng ký. Đăng ký = tài khoản thật, nhà trọ trống.
- Đội tạo được tài khoản thử nghiệm có mật khẩu, theo kịch bản dữ liệu, và làm mới được.
- Giả lập tiền về chỉ có ở tài khoản thử nghiệm.

## Không làm
- Không xóa các nhà trọ demo cũ trong DynamoDB (xóa trên AWS không lấy lại được). Chúng không còn đường vào, cứ để nguyên.
- Không làm trang quản trị trên web để tạo tài khoản thử nghiệm.
- Không làm quên/đặt lại mật khẩu.

## Điều phải tránh (làm vậy là hỏng dù code chạy)
- Người ngoài tự bật được giả lập tiền về cho tài khoản của mình → giao dịch giả lẫn vào dữ liệu thật (trái mục 10 PROJECT.md).
- Mật khẩu tài khoản thử nghiệm nằm trong repo.
- Giám khảo dùng chung một nhà trọ và giẫm lên dữ liệu của nhau.

## Ràng buộc
- AWS sandbox: mọi thao tác AWS chạy trong CloudShell, script đọc tên bảng từ biến môi trường (`TABLE_NAME`, như `deploy.sh`).
- Sau 23:59:59 ngày 03/12/2026 không cập nhật sản phẩm: chạy script lần cuối trước mốc này.
- Giữ nguyên các lớp kiểm tra đọc ảnh đồng hồ và nguyên tắc "AI không tự tính tiền".
- Test phải xanh (hiện 95 test).

## Các hướng đã cân nhắc
Phần tiền về:
- A. Bỏ hẳn giả lập, chỉ dựa SePay thật: gọn nhất, nhưng giám khảo không tự thử được cảnh tiền về và phụ thuộc việc đăng ký SePay kịp.
- B. Giữ giả lập cho mọi tài khoản thật: giám khảo thử được ngay, nhưng trái mục 10 và tiền giả lẫn vào doanh thu thật.
- **C. Chỉ tài khoản do đội tạo mới có giả lập — ĐÃ CHỌN.** Giữ nguyên tắc mục 10, giám khảo vẫn thử trọn luồng.

Dữ liệu ban đầu của tài khoản giám khảo:
- 1. Trống: khoe được "tạo nhà trọ bằng một câu chat" nhưng nhiều bước, dễ vấp.
- 2. Đội nhập tay qua app: không còn code dựng dữ liệu, nhưng tốn công và không làm mới được.
- **3. Script trong CloudShell điền dữ liệu theo kịch bản, chạy lại được — ĐÃ CHỌN**, mở rộng thành nhiều kịch bản (trắng hoặc có dữ liệu). Đánh đổi: vẫn giữ code dựng dữ liệu, chỉ bỏ đường công khai.

## Thiết kế (đã chốt với người dùng)
**Người ngoài:** trang chủ chỉ có Đăng nhập và Đăng ký. Đăng ký tạo tài khoản thật, nhà trọ trống. Bỏ nút "Dùng thử ngay", `/api/demo/start`, `MAX_DEMO_ACCOUNTS`.

**Tài khoản thử nghiệm:** script `backend/scripts/tai_khoan_thu.py`, chạy trong CloudShell:
```
python scripts/tai_khoan_thu.py --ten giamkhao1 --kich-ban co_du_lieu
python scripts/tai_khoan_thu.py --ten test_trong --kich-ban trong
```
- Tự sinh mật khẩu và in ra màn hình; không lưu vào repo. Đội chép vào hướng dẫn PDF.
- Tên đã có → xóa dữ liệu nhà trọ cũ và điền lại theo kịch bản; giữ nguyên mật khẩu.
- Kịch bản ban đầu: `trong` (nhà trọ trống) và `co_du_lieu` (6 phòng, 2 kỳ hóa đơn, như demo hiện tại). Mỗi kịch bản là một hàm; thêm kịch bản = thêm hàm.
- Tài khoản tạo bằng script có cờ `thu_nghiem` trong profile. Chỉ cờ này mới bật: nút giả lập tiền về (API đổi thành `/api/gia-lap/tien-ve`), nhãn "THỬ NGHIỆM · dữ liệu giả", dòng cảnh báo trên trang hóa đơn người thuê.
- 3 ảnh đồng hồ mẫu trong khung chat chỉ hiện với kịch bản `co_du_lieu` (ảnh đã chỉnh khớp chỉ số kỳ trước P2/P3/P4 của kịch bản này).

**Khác:**
- Test: helper dựng dữ liệu đổi sang tạo tài khoản rồi gọi hàm kịch bản, thay cho gọi `/api/demo/start`.
- Tài liệu: sửa PROJECT.md trước (mục 10, 12, 14 thêm dòng quyết định, 17), sau đó README (mục "Tài khoản", SePay, dữ liệu giả).
- PROJECT.md 17.5: chạy script lần cuối trước 23:59 ngày 03/12.

## Để người làm tự quyết
- Tên trường cụ thể trong profile (ví dụ `thu_nghiem: true`, `kich_ban: "co_du_lieu"`) và cách frontend nhận biết kịch bản để hiện ảnh mẫu.
- Cách xóa dữ liệu nhà trọ cũ khi làm mới (query theo partition `CT#<ct>` rồi xóa từng mục, kể cả các khóa phụ như mã hóa đơn, token link hóa đơn trỏ về nhà trọ đó).
- Tài khoản thử nghiệm có được sửa tài khoản ngân hàng không (demo cũ thì khóa).
- Cách chạy script trong CloudShell (cài phụ thuộc, biến môi trường) — ghi vào PROJECT.md mục 17.3.

# Trọ Nhàn — Trợ lý AI tính và thu tiền phòng trọ

Bài dự thi **MoMo Tech Contest 2026**, chủ đề **Trợ lý AI**. ("Trọ Nhàn" là tên tạm.)

Chủ trọ chụp ảnh đồng hồ điện và nhắn tin tiếng Việt tự nhiên. AI đọc chỉ số, hiểu yêu cầu và tạo **bản nháp** để chủ trọ duyệt. Code tính tiền. Người thuê mở một đường link để xem hóa đơn và quét VietQR. Tiền về được khớp tự động theo mã hóa đơn trong nội dung chuyển khoản.

## Dùng thử

- **Link sản phẩm:** https://momo-tech-2026.vercel.app
- **Tài khoản:** đăng nhập bằng tài khoản thử nghiệm ghi trong bản hướng dẫn 1 trang (đã có sẵn nhà trọ 6 phòng, 2 kỳ dữ liệu giả và nút giả lập tiền về), hoặc tự đăng ký để bắt đầu từ nhà trọ trống. Tài khoản thử nghiệm do đội tạo bằng `backend/scripts/tai_khoan_thu.py`.

Kịch bản thử nhanh:
1. Trong khung chat, chọn ảnh đồng hồ mẫu của một phòng rồi gửi. Bản nháp chỉ số hiện ra để duyệt.
2. Nhắn *"phòng 3 trừ 200k tiền sửa vòi nước"*, rồi *"lập hóa đơn tháng này"*, và bấm **Duyệt**.
3. Mở tab **Hóa đơn** → **Trang người thuê** để xem VietQR.
4. Mở tab **Tiền về**, thử 4 nút giả lập: đúng mã, chuyển thiếu, trả gộp 2 tháng (cần lập hóa đơn tháng này trước), quên ghi nội dung (khớp tay).
5. Hỏi *"ai còn nợ?"*.

## Nguyên tắc

- **AI không tự tính tiền.** Mọi phép tính tiền là hàm thuần trong `backend/billing/`, số nguyên VND, có unit test.
- **Người duyệt mọi thay đổi** do AI đề xuất (chỉ số, hóa đơn, khoản cộng trừ).
- **Đọc ảnh đồng hồ có nhiều lớp kiểm tra:** định vị, cắt ảnh, 2 lần đọc đối chiếu, so với chỉ số kỳ trước. Ảnh chưa chắc thì hỏi lại.
- **Khớp tiền về chỉ bằng code.** Giao dịch thiếu mã hóa đơn do chủ trọ tự khớp hoặc bỏ qua.

## Kiến trúc

```
Next.js (static export, Vercel)
        │ HTTPS
AWS Lambda + Function URL ──► Amazon Bedrock AgentCore Runtime (agent)
        │                              │
        └──── DynamoDB + S3 ◄──────────┘          SePay ──webhook──► Lambda
                     Mô hình: Amazon Nova (Bedrock) · DeepSeek (đọc ảnh đồng hồ)
```

AgentCore lỗi thì Lambda tự chạy agent tại chỗ.

| Thư mục | Nội dung |
|---|---|
| `web/` | Giao diện chủ trọ (`/app`) và trang người thuê (`/hoa-don?t=`) |
| `backend/billing/` | Hàm tính tiền, chia tiền về, kiểm tra chỉ số, mã hóa đơn |
| `backend/app/` | API (`handler`), nghiệp vụ (`service`), agent, đọc ảnh (`vision`), lưu trữ |
| `backend/agentcore_app.py` | Điểm vào của agent trên AgentCore Runtime |
| `backend/tests/` | Test với Bedrock và S3 giả |
| `infra/` | Script deploy chạy trong AWS CloudShell |
| `demo-data/` | Ảnh đồng hồ dùng để đo mô hình |

## Chạy ở máy local

Cần Python ≥ 3.12 với [uv](https://docs.astral.sh/uv/), và Node.js. Không cần tài khoản AWS.

```bash
# 1. API (dữ liệu trong bộ nhớ, AI giả theo quy tắc — chỉ để thử giao diện)
cd backend
uv sync
uv run python scripts/dev_server.py        # http://localhost:8787, in sẵn 2 tài khoản thử nghiệm + mật khẩu

# 2. Giao diện (cửa sổ khác)
cd web
echo "NEXT_PUBLIC_API_URL=http://localhost:8787" > .env.local
npm ci
npm run dev                                # http://localhost:3000
```

Kiểm tra:

```bash
cd backend && uv run pytest
cd web && npx next typegen && npx tsc --noEmit && npx eslint .
```

## Deploy

Mọi thao tác AWS chạy trong **AWS CloudShell** (region `us-east-1`), dùng các IAM role do ban tổ chức tạo sẵn.

```bash
bash infra/deploy.sh              # DynamoDB, S3, Lambda, Function URL
bash infra/deploy_agentcore.sh    # agent lên AgentCore Runtime, rồi cập nhật lại Lambda
```

Lần sau chỉ cần `git pull && bash infra/deploy_agentcore.sh`. Secret nằm ở `~/.phongtro.env` trong CloudShell, không nằm trong repo. Nhập khóa DeepSeek bằng `bash infra/cau_hinh_deepseek.sh`.

Giao diện: Vercel nối với repo, đặt biến `NEXT_PUBLIC_API_URL` bằng Function URL của Lambda.

Webhook SePay: `POST <Function URL>/webhooks/sepay`, header `Authorization: Apikey <SEPAY_API_KEY>`.

## Công nghệ sử dụng

- **Giao diện:** TypeScript, Next.js (static export), React, Tailwind CSS.
- **Backend:** Python 3.12.
- **AWS:** Lambda, Bedrock, Bedrock AgentCore Runtime, DynamoDB, S3, CloudWatch Logs, CloudShell.
- **Hosting giao diện:** Vercel.
- **Thanh toán:** chuỗi VietQR theo chuẩn EMVCo/NAPAS, tạo ngay trong trình duyệt.

## Thư viện mã nguồn mở

Phiên bản đầy đủ, gồm cả phụ thuộc gián tiếp, nằm trong `web/package-lock.json` và `backend/uv.lock`.

| Thư viện | Dùng cho | Giấy phép |
|---|---|---|
| next, eslint-config-next | Khung giao diện | MIT |
| react, react-dom | Giao diện | MIT |
| tailwindcss, @tailwindcss/turbopack | CSS | MIT |
| lucide-react | Biểu tượng | ISC |
| qrcode | Vẽ mã QR | MIT |
| typescript | Biên dịch | Apache-2.0 |
| eslint | Kiểm tra mã | MIT |
| @types/node, @types/react, @types/react-dom, @types/qrcode | Kiểu TypeScript | MIT |
| Be Vietnam Pro (tải qua `next/font/google`) | Phông chữ | SIL OFL 1.1 |
| boto3, botocore | Gọi AWS | Apache-2.0 |
| Pillow | Cắt, xoay ảnh đồng hồ | MIT-CMU |
| bedrock-agentcore | Chạy agent trên AgentCore | Apache-2.0 |
| bedrock-agentcore-starter-toolkit | Công cụ deploy agent | Apache-2.0 |
| uv | Quản lý môi trường Python | MIT hoặc Apache-2.0 |
| pytest | Kiểm thử | MIT |

## Công cụ AI đã dùng

**Mô hình chạy trong sản phẩm:**

| Mô hình | Việc | Dữ liệu gửi đi |
|---|---|---|
| Amazon Nova Pro (Bedrock) | Chat, hiểu lệnh, gọi công cụ (mặc định; dự phòng khi DeepSeek lỗi hoặc hết ngân sách) | Tin nhắn của chủ trọ, dữ liệu nhà trọ |
| DeepSeek V4.1 Flash (API ngoài AWS) | Chat khi bật `MODEL_CHAT=deepseek:flash` **[NHÓM XÁC NHẬN: có bật khi nộp không]** | Tin nhắn của chủ trọ, sổ trọ tóm tắt (tên người thuê, số người, chỉ số, tiền nợ). Không gửi số điện thoại |
| DeepSeek V4.1 Flash (API ngoài AWS) | Đọc ảnh đồng hồ | Ảnh chủ trọ gửi trong chat |
| Amazon Nova Pro và Nova 2 Lite | Dự phòng đọc ảnh đồng hồ khi DeepSeek lỗi hoặc hết ngân sách | Ảnh chủ trọ gửi trong chat |

**Công cụ hỗ trợ lập trình:** Claude Code (Anthropic).
**[NHÓM XÁC NHẬN]** Bổ sung Kiro hoặc công cụ AI khác nếu thành viên có dùng.

## Dịch vụ bên thứ ba

- **SePay:** gửi webhook khi tài khoản ngân hàng của chủ trọ có tiền vào. Dữ liệu đi qua SePay: ngân hàng, số tài khoản, thời gian, số tiền, nội dung chuyển khoản, mã tham chiếu. Tài khoản thử nghiệm dùng nút giả lập, không qua SePay.
  **[NHÓM XÁC NHẬN]** Ghi rõ đã đăng ký và thử với tài khoản SePay thật hay chưa.
- **DeepSeek API:** ảnh gửi trong chat được chuyển tới máy chủ DeepSeek để đọc chỉ số. Nếu bật DeepSeek cho chat, tin nhắn và sổ trọ tóm tắt (tên người thuê, số người, chỉ số, tiền nợ) cũng đi qua DeepSeek; số điện thoại người thuê không bao giờ được đưa cho AI.
- **Vercel:** phục vụ giao diện tĩnh.

## Tài sản có sẵn

**[NHÓM XÁC NHẬN]** Không có mã nguồn, mẫu hay boilerplate nào do đội viết trước ngày 20/11/2026 (commit đầu tiên của repo: 28/11/2026). `web/` được khởi tạo từ mẫu của Next.js.

## Dữ liệu

- Dữ liệu trong các tài khoản thử nghiệm (tên, số điện thoại, số tài khoản, chỉ số, giao dịch) là **dữ liệu giả** do đội tạo.
- Ảnh đồng hồ trong `demo-data/benchmark/` và `web/public/mau/`.
  **[NHÓM XÁC NHẬN]** Ghi nguồn từng nhóm ảnh (ai chụp, được ai cho phép dùng) trước khi nộp.

## Tài nguyên do ban tổ chức cung cấp

Tài khoản AWS Sandbox (IAM user và các IAM role tạo sẵn).

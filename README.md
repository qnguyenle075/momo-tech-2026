# Trọ Nhàn: trợ lý AI tính và thu tiền phòng trọ

Bài dự thi **MoMo Tech Contest 2026**, chủ đề **Trợ lý AI**.

Chủ trọ chụp ảnh công tơ và nhắn tin bằng tiếng Việt thường ngày. Trợ lý đọc chỉ số, hiểu yêu cầu và soạn **bản nháp**; chủ trọ bấm **Duyệt** thì mới có hiệu lực. Tiền do code tính theo bảng giá của chủ trọ, AI không tự cộng trừ. Người thuê mở một đường link để xem hóa đơn, quét mã VietQR, rồi gửi ảnh biên lai; trợ lý đối chiếu biên lai, chủ trọ xem app ngân hàng và duyệt.

## Dùng thử

**Link sản phẩm:** https://tronhan.vercel.app

Tự dựng một nhà trọ từ đầu và đi trọn một vòng thu tiền (khoảng 10 phút). Mỗi lần trợ lý soạn xong, vào **Chờ duyệt** bấm **Duyệt** (dưới tin trả lời có nút dẫn thẳng tới đó).

1. **Đăng ký:** trang Đăng nhập → tab **Đăng ký**, nhập tên nhà trọ, tên đăng nhập, mật khẩu (nhập 2 lần).
2. **Tạo nhà trọ** (mục **Trợ lý**), nhắn:
   *"Nhà tôi có 3 phòng, giá 2tr5 một tháng, điện 3k5 một số, nước 100k mỗi người, wifi 50k mỗi phòng, gửi xe 100k mỗi chiếc"* → Duyệt.
3. **Người thuê và chỉ số đầu:**
   *"Phòng 1 có 2 người, tên An, 1 chiếc xe máy, chỉ số điện đầu là 1200"* → Duyệt.
4. **Tài khoản nhận tiền:** mục **Cài đặt** → Tài khoản nhận tiền: chọn ngân hàng, nhập số tài khoản và tên chủ tài khoản. Hóa đơn sẽ có mã VietQR theo tài khoản này.
5. **Chốt số cuối tháng:** chụp công tơ rồi gửi kèm *"phòng 1"* (dán ảnh bằng Ctrl+V cũng được), hoặc gõ *"điện phòng 1 là 1290"* → Duyệt.
6. **Lập hóa đơn:** *"phòng 1 trừ 50k tiền sửa khóa"*, rồi *"lập hóa đơn phòng 1"* → Duyệt. Mã VietQR hiện ngay sau khi duyệt.
7. **Gửi cho người thuê:** *"soạn tin nhắc phòng 1 đóng tiền"* → trợ lý soạn tin kèm link. Mở link đó (đóng vai người thuê): có từng khoản, mã VietQR và nút **"Tôi đã chuyển khoản, gửi biên lai"**. Gửi một ảnh biên lai chuyển khoản.
8. **Duyệt biên lai:** quay lại **Chờ duyệt**. Trợ lý đã đối chiếu số tiền, mã hóa đơn, tài khoản nhận và dấu hiệu chỉnh sửa; bấm Duyệt để ghi thu. Xem lại ở **Sổ thu** (lọc ngày, biểu đồ, theo phòng, theo cách trả).
9. **Thử thêm:**
   - *"ai còn nợ?"*, *"phòng 1 chốt số điện tháng này chưa?"*
   - *"tạo hóa đơn tiền cọc 2 triệu cho phòng 1"*: hóa đơn riêng một khoản, có mã QR riêng.
   - *"phòng 1 chưa trả tiền đâu, ghi nhầm rồi"*: hủy ghi thu.
   - *"phòng 1 trả phòng"*: chỉ được khi đã trả đủ; phòng thành trống, hóa đơn cũ xóa, chỉ số công tơ giữ lại.

Muốn xem ngay một nhà trọ có sẵn dữ liệu thì dùng tài khoản thử nghiệm ghi trong bản hướng dẫn 1 trang (6 phòng, dữ liệu giả tháng 9 và 10/2026, có ảnh công tơ mẫu trong khung chat). Tài khoản này do đội tạo bằng `backend/scripts/tai_khoan_thu.py`; mọi màn hình ghi rõ "dữ liệu giả".

## Chức năng

| Nhóm | Chức năng |
|---|---|
| Thiết lập | Tạo nhà trọ bằng một câu nhắn (số phòng, giá phòng, điện, nước theo khối hoặc theo người, các phí khác với đơn vị tùy ý: theo phòng, theo người, theo số lượng như số xe). Sửa bảng giá bằng câu nhắn. |
| Chỉ số | Gửi ảnh công tơ kèm tên phòng (một hoặc nhiều ảnh; dán Ctrl+V hoặc kéo thả cũng được), hoặc gõ số. Ảnh mờ thì hỏi lại, không đoán. |
| Hóa đơn | Lập hóa đơn tháng (code tính); khoản cộng/trừ; hóa đơn riêng một khoản (tiền cọc, phí thu riêng) với số tiền chủ trọ nói rõ. |
| Thu tiền | Người thuê quét VietQR, gửi ảnh biên lai trên trang hóa đơn; trợ lý đối chiếu, chủ trọ duyệt. Ghi thu tiền mặt bằng nút hoặc câu nhắn. Hủy ghi thu khi ghi nhầm. |
| Sổ thu | Mọi khoản tiền đã nhận lưu riêng, chỉ thêm, không sửa, không mất khi hóa đơn bị xóa. Lọc ngày, biểu đồ, theo phòng, theo cách trả. |
| Phòng | Người thuê, số người, số xe, giá riêng. **Trả phòng chỉ khi đã trả đủ tiền**; trả phòng xóa thông tin người thuê và hóa đơn của phòng, giữ chỉ số công tơ. |
| Hợp đồng | *"làm hợp đồng phòng 1 từ hôm nay, 12 tháng, cọc 2tr5"* → bản nháp → trang hợp đồng thuê phòng khổ A4 để **in ra ký tay**. Điều khoản là mẫu cố định trong code (AI không viết điều khoản); AI chỉ điền ngày bắt đầu, thời hạn, tiền cọc; giá và phí lấy từ sổ trọ; số tiền ghi kèm bằng chữ. Thông tin chủ trọ (họ tên, CCCD…) nhập một lần ở Cài đặt; người thuê tự ghi CCCD, ngày sinh, địa chỉ lên bản in. |
| Trợ lý | Trả lời số liệu từ sổ trọ (ai nợ, chốt số chưa, tháng trước dùng bao nhiêu), soạn tin nhắc nợ kèm link hóa đơn, nhiều cuộc trò chuyện riêng, lịch sử hiện lại cả ảnh đã gửi. |

## Nguyên tắc

- **AI không tự tính tiền.** Mọi phép tính tiền là hàm thuần trong `backend/billing/`, số nguyên VND, có unit test. Với hóa đơn riêng, AI chỉ chép số tiền chủ trọ viết; code kiểm tra số đó có trong câu nhắn.
- **Mọi thay đổi AI đề xuất là bản nháp** chờ chủ trọ duyệt (chỉ số, hóa đơn, khoản cộng trừ, ghi thu, hủy ghi thu, biên lai, trả phòng, bảng giá, hợp đồng).
- **Nhiều việc nối nhau trong một tin nhắn, duyệt một lần.** Ví dụ *"điện phòng 1 là 1290, lập hóa đơn luôn"*: trợ lý soạn bản nháp chỉ số và bản nháp hóa đơn nối tiếp; duyệt bản hóa đơn là duyệt luôn chỉ số. Hệ thống thử việc sau trên bản sao dữ liệu (coi như việc trước đã duyệt), và khi duyệt thì soạn lại trên dữ liệu thật với đủ mọi kiểm tra. Bỏ bản trước thì bản nối tiếp bị bỏ theo.
- **Đọc ảnh công tơ có nhiều lớp kiểm tra:** định vị dãy số, cắt và xoay ảnh, hai lần đọc độc lập rồi đối chiếu, so với chỉ số kỳ trước. Lệch hoặc không chắc thì hỏi lại chủ trọ.
- **Biên lai không tự thành "đã thu".** Biên lai có thể làm giả: AI chỉ đọc, code đối chiếu và báo chỗ lệch, chủ trọ xem app ngân hàng rồi mới duyệt.
- **Kỳ thu:** từ ngày 1 đến 15 của tháng vẫn thu cho tháng trước; từ ngày 16 sang kỳ tháng đó (`backend/app/ky.py`).

## Kiến trúc

```
Trình duyệt (chủ trọ /app, người thuê /hoa-don?t=)
        │  Next.js static export trên Vercel
        │  HTTPS
AWS Lambda + Function URL ──────► Amazon Bedrock AgentCore Runtime (agent chat)
        │                                     │
        ├── DynamoDB (một bảng) ◄─────────────┤
        ├── S3 (ảnh công tơ, ảnh biên lai)    │
        └── đọc ảnh: DeepSeek V4.1 Flash, lỗi thì Amazon Nova (Bedrock)
            chat: Amazon Nova Pro (Bedrock)
```

- AgentCore lỗi thì Lambda chạy agent tại chỗ.
- Trang người thuê dùng token ngẫu nhiên trong link, không cần đăng nhập.
- Bảo vệ ngân sách: tổng chi phí AI bị chặn bởi `BUDGET_USD`; mỗi nhà trọ có giới hạn số lượt gọi AI mỗi ngày (`QUOTA_AI_CALLS_PER_DAY`); DeepSeek có ngân sách riêng (`DEEPSEEK_BUDGET_USD`), hết thì tự chuyển sang Nova.

| Thư mục | Nội dung |
|---|---|
| `web/` | Giao diện chủ trọ (`/app`), trang người thuê (`/hoa-don?t=`), trang giới thiệu |
| `backend/billing/` | Hàm tính tiền, chia tiền, kiểm tra chỉ số, mã hóa đơn |
| `backend/app/` | API (`handler`), nghiệp vụ (`service`), agent, đọc ảnh (`vision`, `ai`), kỳ thu (`ky`), lưu trữ (`store`) |
| `backend/agentcore_app.py` | Điểm vào của agent trên AgentCore Runtime |
| `backend/tests/` | Test với Bedrock, S3 giả và kho dữ liệu trong bộ nhớ |
| `backend/scripts/` | Server chạy local, tạo tài khoản thử nghiệm, benchmark trợ lý, xem dấu vết hội thoại |
| `infra/` | Script deploy chạy trong AWS CloudShell |
| `demo-data/` | Ảnh công tơ dùng để đo độ chính xác đọc ảnh |

## Chạy ở máy local

Cần Python ≥ 3.12 với [uv](https://docs.astral.sh/uv/), và Node.js. Không cần tài khoản AWS.

```bash
# 1. API: dữ liệu trong bộ nhớ, AI GIẢ theo quy tắc (chỉ để thử giao diện, không gọi mô hình thật)
cd backend
uv sync
uv run python scripts/dev_server.py        # http://localhost:8787, in ra 2 tài khoản thử nghiệm và mật khẩu

# 2. Giao diện (cửa sổ khác)
cd web
echo "NEXT_PUBLIC_API_URL=http://localhost:8787" > .env.local
npm ci
npm run dev                                # http://localhost:3000
```

Kiểm tra:

```bash
cd backend && uv run pytest                                  # 328 test
cd web && npx next typegen && npx tsc --noEmit && npx eslint .
```

Đo trợ lý với mô hình thật (chạy trong CloudShell): `uv run python scripts/benchmark_chat.py`, gồm 26 tình huống hội thoại lấy từ lỗi thật đã gặp.

## Deploy

Mọi thao tác AWS chạy trong **AWS CloudShell** (region `us-east-1`), dùng các IAM role do ban tổ chức tạo sẵn.

```bash
bash infra/deploy.sh              # lần đầu: DynamoDB, S3, Lambda, Function URL
bash infra/deploy_agentcore.sh    # agent lên AgentCore Runtime, rồi cập nhật Lambda
```

- Lần sau: `git pull && bash infra/deploy_agentcore.sh`.
- Cấu hình và secret nằm ở `~/.phongtro.env` trong CloudShell, không nằm trong repo. Khóa DeepSeek nhập bằng `bash infra/cau_hinh_deepseek.sh`.
- `PUBLIC_WEB_URL` trong `~/.phongtro.env` phải là tên miền giao diện (`https://tronhan.vercel.app`), vì link hóa đơn gửi người thuê dùng tên miền này.
- Giao diện: Vercel nối với repo, thư mục gốc `web/`, đặt biến `NEXT_PUBLIC_API_URL` bằng Function URL của Lambda.

## Công nghệ sử dụng

- **Giao diện:** TypeScript, Next.js 16 (static export), React 19, Tailwind CSS 4.
- **Backend:** Python 3.12.
- **AWS:** Lambda (Function URL), Bedrock, Bedrock AgentCore Runtime, DynamoDB, S3, CloudWatch Logs, CloudShell.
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
| Hanken Grotesk, Geist Mono, Tinos (tải qua `next/font/google`) | Phông chữ (Tinos: dự phòng cho Times New Roman trên hợp đồng) | SIL OFL 1.1 (Tinos: Apache-2.0) |
| boto3, botocore | Gọi AWS | Apache-2.0 |
| Pillow | Cắt, xoay ảnh công tơ | MIT-CMU |
| bedrock-agentcore | Chạy agent trên AgentCore | Apache-2.0 |
| bedrock-agentcore-starter-toolkit | Công cụ deploy agent | Apache-2.0 |
| uv | Quản lý môi trường Python | MIT hoặc Apache-2.0 |
| pytest | Kiểm thử | MIT |

## Công cụ AI đã dùng

**Mô hình chạy trong sản phẩm:**

| Mô hình | Việc | Dữ liệu gửi đi |
|---|---|---|
| Amazon Nova Pro (Bedrock) | Chat: hiểu lệnh, gọi công cụ, trả lời. Dự phòng đọc ảnh khi DeepSeek lỗi hoặc hết ngân sách | Tin nhắn của chủ trọ, sổ trọ tóm tắt (tên người thuê, số người, chỉ số, tiền nợ). Không gửi số điện thoại |
| Amazon Nova 2 Lite (Bedrock) | Dự phòng đọc ảnh công tơ (lần đọc thứ hai) | Ảnh công tơ |
| DeepSeek V4.1 Flash (API ngoài AWS) | Đọc ảnh công tơ (định vị và đọc từng ô số) | Ảnh chủ trọ gửi trong chat |
| DeepSeek V4.1 Flash (API ngoài AWS) | **Đọc ảnh biên lai chuyển khoản** người thuê gửi | Ảnh biên lai: có thể chứa tên người chuyển, tên và số tài khoản người nhận, số tiền, nội dung, mã giao dịch |
| DeepSeek V4.1 Flash (API ngoài AWS) | Chat khi đặt `MODEL_CHAT=deepseek:flash` **[NHÓM XÁC NHẬN: có bật khi nộp không; mặc định là Nova Pro]** | Như dòng Nova Pro ở trên |

**Công cụ AI hỗ trợ làm sản phẩm:**
- **Claude Code (Anthropic):** hỗ trợ lập trình.
- **Hallmark** (skill thiết kế giao diện cho Claude Code, https://github.com/Nutlope/hallmark): bộ quy tắc và script dựng token màu, phông, vân giấy (`web/app/tokens.css`, `web/app/base.css`, `web/public/tex/`) và kiểm tra giao diện. **[NHÓM XÁC NHẬN: giấy phép của Hallmark]**
- **Google Gemini:** tạo 3 ảnh minh họa ở trang giới thiệu (`web/public/anh/buoc-1.jpg` … `buoc-3.jpg`). Đây là ảnh minh họa, không phải ảnh khách hàng; mọi con số đặt trên ảnh lấy từ ảnh công tơ và giao diện thật.
- **[NHÓM XÁC NHẬN]** Bổ sung Kiro hoặc công cụ AI khác nếu thành viên có dùng.

## Dịch vụ bên thứ ba

- **DeepSeek API:** ảnh công tơ và **ảnh biên lai** được gửi tới máy chủ DeepSeek (ngoài AWS) để đọc. Biên lai có thể chứa tên người và số tài khoản. Nếu bật DeepSeek cho chat, tin nhắn và sổ trọ tóm tắt cũng đi qua DeepSeek; số điện thoại người thuê không bao giờ được đưa cho AI.
- **Vercel:** phục vụ giao diện tĩnh.

## Tài sản có sẵn

**[NHÓM XÁC NHẬN]** Không có mã nguồn, mẫu hay boilerplate nào do đội viết trước ngày 20/11/2026 (commit đầu tiên của repo: 28/11/2026). `web/` được khởi tạo từ mẫu của Next.js. Token giao diện và vân giấy do script của Hallmark tạo (xem mục Công cụ AI).

## Dữ liệu

- Dữ liệu trong các tài khoản thử nghiệm (tên, số điện thoại, số tài khoản, chỉ số, giao dịch) là **dữ liệu giả** do đội tạo. Sản phẩm không dùng dữ liệu cá nhân thật.
- Thông tin chủ trọ để in hợp đồng (họ tên, ngày sinh, số CCCD, ngày và nơi cấp, địa chỉ, SĐT) do chính chủ trọ nhập, lưu trong DynamoDB của nhà trọ đó, chỉ hiện cho chủ trọ và trên hợp đồng; **không bao giờ gửi cho mô hình AI** (có test kiểm tra). App không lưu CCCD của người thuê.
- Ảnh công tơ trong `demo-data/benchmark/` và `web/public/mau/`. **[NHÓM XÁC NHẬN]** Ghi nguồn từng nhóm ảnh (ai chụp, được ai cho phép dùng).
- Ảnh chụp màn hình sản phẩm trên trang giới thiệu (`web/public/anh/tong-quan.jpg`, `nguoi-thue.jpg`) chụp từ tài khoản thử nghiệm.

## Tài nguyên do ban tổ chức cung cấp

Tài khoản AWS Sandbox (IAM user và các IAM role tạo sẵn).

# PROJECT.md — Trợ lý AI quản lý tiền phòng trọ

> Tài liệu gốc của dự án. **Mọi thành viên và mọi AI agent làm việc trên repo này phải đọc file này trước.**
> Khi một quyết định thay đổi, cập nhật file này trước rồi mới viết code (xem mục 14 – Nhật ký quyết định).
>
> Cập nhật lần cuối: 29/11/2026 · Trạng thái: **Đã chạy trọn luồng trên AWS + Vercel, 141 test qua (29/11: tiền về khớp bằng code, bỏ biên lai; chia lại file; bỏ demo, thêm tài khoản thử nghiệm; cài ngân hàng, chỉ số đầu), nhưng CÒN NHIỀU LỖI (đội đã ghi nhận, chưa liệt kê hết). Đang BÀN GIAO cho người khác — đọc mục 17 trước tiên.**

---

## 1. Tóm tắt một đoạn

Trợ lý AI giúp **chủ phòng trọ nhỏ** tính và thu tiền hàng tháng **mà không phải nhập liệu**. Chủ trọ chỉ cần chụp ảnh đồng hồ điện nước và nhắn tin bằng tiếng Việt tự nhiên. AI đọc chỉ số, hiểu yêu cầu, lập hóa đơn, soạn tin nhắn gửi kèm mã VietQR. Tiền về được SePay báo và code tự khớp với hóa đơn theo mã trong nội dung chuyển khoản. Người thuê chỉ cần mở một đường link để xem hóa đơn và trả tiền, không cần cài app.

Tên sản phẩm: **chưa chốt** (TBD).

---

## 2. Bối cảnh cuộc thi (ràng buộc cứng)

Cuộc thi: **MoMo Tech Contest 2026**, đề bài *"Imagine the Future Workspace (Human Centered. AI Powered)"*.

### 2.1 Yêu cầu của đề
- Sản phẩm phải thuộc ít nhất 1 trong 3 chủ đề: **Trợ lý AI** / An ninh mạng / Chống lừa đảo.
  - Dự án này thuộc chủ đề chính **Trợ lý AI** (trợ lý tài chính và trợ lý thanh toán cho chủ trọ). ~~Tính năng cảnh báo biên lai giả chạm thêm chủ đề **Chống lừa đảo**.~~ (bỏ 29/11: SePay xác nhận tiền thật nên không cần biên lai, xem mục 14)
- **AI phải là thành phần cốt lõi**, không được chỉ là tính năng phụ.
- Sản phẩm phải **dùng được trực tuyến**: giám khảo tự truy cập và tự dùng, không phụ thuộc máy của đội.
- Sản phẩm phải là bản dùng thật, không phải bản mẫu hay bản trình diễn.

### 2.2 Lịch (giờ GMT+7)
| Mốc | Thời gian |
|---|---|
| **Hạn nộp bài** | **23:59:59 ngày 03/12/2026**. Mục tiêu nội bộ: nộp xong **trước 12:00 ngày 03/12** |
| Công bố 5 đội vào chung kết | 08/12/2026 |
| Chung kết (Techday), thi trực tiếp tại TP.HCM | 11/12/2026 |

### 2.3 Thành phần bài nộp
| Thành phần | Yêu cầu |
|---|---|
| Hướng dẫn sử dụng | PDF, **tối đa 1 trang A4**, có link sản phẩm và tài khoản dùng thử |
| Mã nguồn | File **.zip**. README phải có: cách chạy, công nghệ sử dụng, **danh sách Tài sản có sẵn, thư viện mã nguồn mở, công cụ AI đã dùng** |
| Slide | PDF, **tối đa 10 trang**, nêu rõ vấn đề và giải pháp. **Không được sửa sau khi nộp**, dùng luôn cho vòng chung kết |
| Video | MP4, **tối đa 3 phút**, quay sản phẩm đang chạy thật |

### 2.4 Các điều luật ảnh hưởng đến kỹ thuật
- **Sau 23:59:59 ngày 03/12, không được sửa code, slide, hay cập nhật sản phẩm đang chạy tại link đã nộp.** Phải khóa bản deploy và tắt mọi cơ chế tự deploy.
- Link sản phẩm phải **chạy ổn định đến hết ngày 11/12/2026**.
- Repo để **private** trong suốt cuộc thi. Không chia sẻ code với đội khác.
- Chỉ thành viên trong đội được trực tiếp viết sản phẩm.
- Dữ liệu cá nhân hoặc dữ liệu doanh nghiệp dùng trong sản phẩm phải được khai báo nguồn và căn cứ sử dụng trong README. Dự án này **chỉ dùng dữ liệu demo tự tạo**.
- Tài nguyên BTC cấp (tài khoản AWS) chỉ được dùng cho mục đích dự thi.

### 2.5 Tiêu chí chấm → hệ quả cho sản phẩm
| Tiêu chí | Sản phẩm cần thể hiện |
|---|---|
| Sáng tạo | Quản lý trọ "không nhập liệu": ảnh và chat thay cho form |
| Chất lượng và độ hoàn thiện | Luồng chính chạy trơn tru end-to-end, giám khảo bấm thử là thấy ngay, không lỗi |
| Tiềm năng tác động | Hàng triệu người thuê trọ và chủ trọ nhỏ. Hướng phát triển: lịch sử trả tiền đúng hạn trở thành dữ liệu tín dụng |

---

## 3. Vấn đề và người dùng

**Vấn đề:** Mỗi cuối tháng, chủ trọ nhỏ (từ vài phòng đến vài chục phòng) phải đi ghi chỉ số từng phòng, tính tay hoặc tính bằng Excel, nhắn tin cho từng người, rồi dò từng khoản chuyển khoản. Việc này dễ sai, dễ quên, dễ bị lừa bằng biên lai giả. Các app quản lý trọ hiện có vẫn bắt chủ trọ nhập liệu thủ công qua form.

| Người dùng | Vai trò | Cách dùng |
|---|---|---|
| **Chủ trọ** (chính) | Quản lý phòng, chốt số, thu tiền | Web app (ưu tiên giao diện điện thoại). Thao tác chính là chat và chụp ảnh |
| **Người thuê** | Xem hóa đơn, trả tiền | Mở link hóa đơn, không cần tài khoản, không cần cài app |

---

## 4. Nguyên tắc thiết kế (BẮT BUỘC tuân thủ)

1. **AI hiểu và đề xuất, code tính tiền, người duyệt.**
   - AI **không bao giờ tự cộng trừ ra số tiền**. Mọi phép tính tiền do hàm thuần (pure function) trong code thực hiện và phải có unit test.
   - AI chỉ chuyển ngôn ngữ tự nhiên hoặc ảnh thành dữ liệu có cấu trúc, rồi gọi tool.
2. **Có người duyệt (human-in-the-loop).** Mọi thay đổi do AI đề xuất (chỉ số, hóa đơn, khoản điều chỉnh, xác nhận thanh toán) đều hiện ra dưới dạng *bản nháp* để chủ trọ bấm **Duyệt** hoặc **Sửa**. Kèm theo độ tin cậy khi AI đọc ảnh.
3. **AI không xác định ảnh thuộc phòng nào.** Chủ trọ luôn nói rõ phòng khi gửi ảnh, ví dụ *"phòng 3"* hoặc *"lần lượt phòng 1, 2, 3"*. AI chỉ đọc chỉ số và kiểm tra hợp lý.
4. **Luôn có đường lui thủ công.** AI đọc sai hay không chắc thì hỏi lại. Chủ trọ luôn gõ tay được con số.
5. **Tiền về chỉ tính là đã thu khi CHỦ TRỌ xác nhận** (duyệt biên lai người thuê gửi sau khi xem app ngân hàng, hoặc ghi tay). AI chỉ đọc và đối chiếu biên lai, không bao giờ tự đánh dấu đã thu. (01/12: thay cho "chỉ SePay hoặc ghi tay", vì bỏ SePay.)
6. **Tiền tệ là số nguyên VND.** Không dùng số thực. Cách làm tròn được cấu hình theo từng nhà trọ.
7. **Tiết kiệm chi phí AI:** dùng mô hình nhỏ làm mặc định, giới hạn token, có cache và rate limit (xem mục 9).

---

## 5. Danh sách chức năng

Mức ưu tiên: **P0** là bắt buộc cho bản nộp · **P1** làm nếu còn thời gian · **P2** chỉ đưa vào slide như hướng phát triển.

### A. Khởi tạo không nhập liệu
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| A1 | Tạo nhà trọ bằng hội thoại | Từ câu *"8 phòng, 2,5tr/tháng, điện 3.500đ/số, nước 100k/người, wifi 50k"*, AI tạo cấu hình giá và danh sách phòng | P0 |
| A2 | Nhập từ sổ tay hoặc Excel cũ | Trích danh sách phòng, người thuê, chỉ số kỳ trước, nợ cũ | P1 |
| A3 | Đọc hợp đồng thuê | Trích giá, tiền cọc, ngày hết hạn, điều khoản; nhắc khi sắp hết hạn | P1 |

### B. Chốt chỉ số cuối tháng
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| B1 | Gửi ảnh đồng hồ kèm tên phòng | Đọc chỉ số đồng hồ cơ hoặc điện tử. **Chủ trọ chỉ định phòng** | P0 |
| B2 | Kiểm tra hợp lý | Phát hiện số nhỏ hơn kỳ trước, tăng đột biến, ảnh mờ; hỏi lại và hiện độ tin cậy | P0 |
| B3 | Người thuê tự gửi chỉ số | AI đọc, chủ trọ chỉ việc duyệt | P1 |
| B4 | Chống gian lận chỉ số | Phát hiện ảnh trùng, ảnh cũ, hoặc số khai không khớp ảnh | P2 |

### C. Tính tiền và hóa đơn
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| C1 | Tự lập hóa đơn | Code tính theo bộ quy tắc giá của nhà trọ (xem mục 8) | P0 |
| C2 | Sửa hóa đơn bằng ngôn ngữ tự nhiên | *"Phòng 3 thêm 1 người từ ngày 15, trừ 200k sửa vòi"* → AI tạo khoản điều chỉnh và hiện phần thay đổi để duyệt | P0 |
| C3 | Giải thích hóa đơn | Diễn giải từng dòng, so sánh với tháng trước | P1 |
| C4 | Vào hoặc trả phòng giữa tháng | Tính tiền theo ngày ở, quyết toán tiền cọc | P1 |

### D. Gửi hóa đơn và thu tiền
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| D1 | Link hóa đơn kèm VietQR | QR chứa sẵn số tiền, nội dung chuyển khoản là mã hóa đơn | P0 |
| D2 | Soạn tin gửi hóa đơn và nhắc nợ | Viết theo giọng chủ trọ, nhắc tăng dần; sao chép sang Zalo hoặc SMS | P0 |
| ~~D3~~ | ~~Đối soát biên lai~~ | **Bỏ 29/11**: SePay đã báo tiền về thật | — |
| ~~D4~~ | ~~Cảnh báo biên lai nghi giả~~ | **Bỏ 29/11** cùng D3 | — |
| D5 | Tự động xác nhận tiền về qua **SePay** | SePay gửi webhook khi tài khoản chủ trọ có tiền vào. **Code khớp trước** theo mã hóa đơn trong nội dung chuyển khoản. Nhiều mã (trả gộp) → chia tiền từ kỳ cũ trước (`billing.phan_bo_tien`); trả thiếu/thừa được ghi chú. Không có mã → "Chưa khớp", chủ trọ **khớp tay** (chọn hóa đơn) hoặc **bỏ qua** (không phải tiền phòng). **Không dùng AI** | P0 |
| D6 | Nút "Giả lập tiền về" | Gửi webhook giả có cùng cấu trúc SePay, để giám khảo thử mà không cần chuyển tiền thật. Chỉ bật cho tài khoản thử nghiệm (do đội tạo bằng script) | P0 |
| D7 | Đối soát từ sao kê hoặc tin nhắn biến động số dư dán tay | Đường lui khi không dùng SePay: khớp hàng loạt như D5 | P2 |

### E. Trợ lý cho chủ trọ
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| E1 | Hỏi đáp trên dữ liệu | *"Ai còn nợ?"*, *"Doanh thu quý này?"* → AI gọi tool truy vấn, không tự bịa số | P0 |
| E2 | Báo cáo tháng tự động | Tổng thu, tổng nợ, bất thường, gợi ý việc cần làm | P1 |
| E3 | Phát hiện bất thường | Tiêu thụ điện nước tăng mạnh, phòng trễ hạn nhiều lần | P1 |
| E4 | Tổng hợp số liệu để kê khai thuế cho thuê nhà | | P2 |

### F. Cho người thuê
| ID | Chức năng | Vai trò của AI | Ưu tiên |
|---|---|---|---|
| F1 | Trang hóa đơn công khai qua link | Xem hóa đơn, quét QR (nội dung chuyển khoản là mã hóa đơn) | P0 |
| F2 | Chatbot hỏi về hóa đơn và nội quy | Trả lời dựa trên dữ liệu và tài liệu chủ trọ cung cấp | P1 |
| F3 | Báo hỏng hóc bằng ảnh | AI phân loại, đánh giá mức khẩn, chuyển cho chủ trọ | P1 |
| F4 | Chia tiền giữa bạn cùng phòng | | P2 |

### G. Nền tảng
| ID | Chức năng | Ưu tiên |
|---|---|---|
| G1 | Cơ chế bản nháp và duyệt cho mọi đề xuất của AI | P0 |
| G2 | Nhật ký: AI đề xuất gì, ai duyệt, lúc nào | P1 |
| G3 | Giới hạn chi phí AI: cache, rate limit, ngắt khi vượt ngưỡng | P0 |

**Phạm vi P0 (vòng khép kín):** tạo nhà trọ → gửi ảnh đồng hồ → lập hóa đơn → sửa bằng câu nói → gửi link QR → tiền về qua SePay (hoặc nút giả lập), code tự khớp → hỏi *"ai còn nợ?"*.
**Ưu tiên P1 khi còn thời gian:** C3, F3.

---

## 6. Luồng người dùng chính (P0)

1. **Khởi tạo:** chủ trọ đăng nhập rồi chat mô tả nhà trọ. AI gọi `tao_nha_tro` (bản nháp) → chủ trọ duyệt → hệ thống tạo phòng và bảng giá. Thêm người thuê cho từng phòng bằng chat hoặc form.
2. **Cuối tháng:** chủ trọ gửi một hoặc nhiều ảnh kèm câu *"lần lượt phòng 1, 2, 3"*. Mô hình đọc ảnh trả về chỉ số và độ tin cậy. Code kiểm tra hợp lý. AI hỏi lại những ảnh chưa chắc. Chủ trọ duyệt các bản nháp `ghi_chi_so`.
3. **Lập hóa đơn:** chủ trọ nói *"lập hóa đơn tháng 11"*. Tool `lap_hoa_don` (code tính tiền) tạo hóa đơn nháp → chủ trọ duyệt.
4. **Điều chỉnh:** chủ trọ nói *"phòng 3 trừ 200k sửa vòi"*. Tool `sua_hoa_don` tạo khoản điều chỉnh nháp, hiện phần thay đổi → chủ trọ duyệt.
5. **Gửi:** tool `soan_tin_nhan` soạn tin, hệ thống tạo link `/hoa-don/{token}` có VietQR → chủ trọ sao chép rồi gửi qua Zalo.
6. **Thanh toán:** người thuê mở link và quét QR (nội dung chuyển khoản chứa sẵn mã hóa đơn).
   - **Tiền về:** SePay gửi webhook đến `POST /webhooks/sepay` → lưu vào `GiaoDich` → code khớp theo mã hóa đơn và số tiền. Khớp đúng thì hóa đơn tự chuyển sang "Đã thu". Không có mã thì giao dịch ở trạng thái "Chưa khớp" để chủ trọ chọn hóa đơn (`POST /api/giao-dich/{id}/khop`) hoặc bỏ qua (`/bo-qua`). Không gọi AI.
   - Tài khoản demo có nút **"Giả lập tiền về"** (D6) để chạy thử luồng này.
7. **Hỏi đáp:** chủ trọ hỏi *"ai còn nợ?"*. AI gọi `tra_cuu_cong_no` và trả lời từ dữ liệu thật.

---

## 7. Kiến trúc kỹ thuật

```
┌────────────────────────────────────────────────┐
│ Frontend: Next.js static export (TypeScript)   │
│  Hosting: Vercel (dự phòng: S3 + CloudFront)   │
│  • /app  : giao diện chủ trọ (chat + ảnh)      │
│  • /hoa-don?t=<token> : trang người thuê       │
└───────────────┬────────────────────────────────┘
                │ HTTPS
┌───────────────▼────────────────────────────────┐
│ Lambda + Function URL (role hackathon-bedrock- │
│ lambda)                                        │
│  • API: CRUD, xác thực, link hóa đơn, VietQR   │
│  • billing/ : hàm tính tiền thuần (có test)    │
│  • Upload ảnh lên S3 qua presigned URL         │
│  • POST /webhooks/sepay  ◄── SePay (tiền về)   │
│  • /internal/* : API cho tool của agent        │
│    (xác thực bằng secret header)               │
└───────┬───────────────────────▲──────┬─────────┘
        │ gọi agent             │ tool │ đọc/ghi
┌───────▼───────────────────────┴┐   ┌─▼────────────────────┐
│ AgentCore Runtime              │   │ Lưu trữ: CHƯA CHỐT   │
│ (role hackathon-bedrock-       │   │ DynamoDB + S3 nếu    │
│  agentcore, direct_code_deploy)│   │ resource policy chạy │
│  Agent: Strands (Python)       │   │ (xem 7.2)            │
│  Mô hình: chỉ Amazon Nova      │   └──────────────────────┘
└────────────────────────────────┘
```
(Ô "Lưu trữ" đã chốt: **DynamoDB on-demand + S3**, cấp quyền qua resource policy — xem 7.2.)

Frontend là trang tĩnh (static export) nên link hóa đơn dùng query string `/hoa-don?t=<token>`, không dùng đường dẫn động.

**Agent chạy trên AgentCore Runtime, Lambda là cổng vào** (cập nhật 28/11, thay cho phương án `/internal/*`):
- Lambda nhận request, kiểm tra đăng nhập và quyền với ảnh, rồi gọi `InvokeAgentRuntime`. Quyền gọi được cấp bằng **resource-based policy trên runtime**, cho role `hackathon-bedrock-lambda`.
- Agent trên AgentCore ([backend/agentcore_app.py](backend/agentcore_app.py)) dùng **chung code** `app/` và `billing/`, đọc ghi **cùng bảng DynamoDB và bucket S3**. Table policy và bucket policy cấp quyền cho cả 2 role.
- Cấu hình không bí mật (tên bảng, mô hình...) được Lambda gửi kèm trong payload, nên không phải đặt biến môi trường cho runtime.
- **Tự chuyển sang chạy trong Lambda:** AgentCore lỗi hoặc chưa có `AGENT_RUNTIME_ARN` thì Lambda tự chạy agent tại chỗ. Phản hồi có trường `chay_tren` (`agentcore` hoặc `lambda`) để biết đang chạy ở đâu.
- Không dùng AgentCore Gateway và Memory, vì cần thêm role hoặc quyền. Lịch sử chat lưu trong DynamoDB.

### 7.1 Mô hình AI
**Chỉ dùng Amazon Nova.** Role BTC cấp cho Lambda và AgentCore chỉ được gọi Nova và Titan Embeddings. Claude và các mô hình qua Marketplace bị chặn. DeepSeek không gọi được từ role.

| Việc | Mô hình (inference profile) | Trạng thái |
|---|---|---|
| Đọc ảnh đồng hồ | `us.amazon.nova-2-lite-v1:0` hoặc `us.amazon.nova-lite-v1:0` | Chọn sau benchmark (T1) |
| Chat, hiểu lệnh, gọi tool | `us.amazon.nova-micro-v1:0` (rẻ nhất) hoặc Nova Lite / Nova 2 Lite | Chọn sau benchmark (T1) |

- Gọi bằng **inference profile** (`us.` ở us-east-1, `apac.` ở ap-southeast-1), không gọi bằng modelId trần.
- Các biến thể `:24k`, `:300k` là Provisioned Throughput, **bị cấm**.
- Lần đầu gọi có thể báo *"Your account is currently being verified"*. Đây không phải bị chặn, chờ dưới 2 giờ rồi gọi lại.

### 7.2 AWS (theo Technical Support FAQ của BTC)
**Tài khoản:**
- Sandbox, đăng nhập console bằng IAM user `Hackathon-011`. **Không có access key**, nên không dùng CLI từ máy local được. → **Mọi thao tác AWS làm trong CloudShell.** CloudShell có sẵn AWS CLI, git, Python, và tự dùng quyền của phiên đăng nhập.
- Ngoài ra đội có tài khoản IAM Identity Center để đăng nhập **Kiro**, IDE AI của AWS. Nếu dùng Kiro thì khai báo trong README.

**Region:** chỉ được dùng `us-east-1` và `ap-southeast-1`; các region khác bị SCP chặn. **Dự án dùng `us-east-1`.**

**Chi phí và thời hạn — RỦI RO LỚN NHẤT:**
- Chạm **20 USD là tài khoản bị khóa (Freeze)**, sản phẩm chết ngay khi giám khảo đang chấm.
- **Không xem được Billing hay Cost Explorer.** Phải tự đếm token và số lượt gọi trong app để ước tính chi phí (xem 9.1).
- **15/12/2026 toàn bộ tài nguyên bị xóa.** Phải sao lưu code và dữ liệu ra ngoài trước ngày này.

**IAM:**
- Không được tạo hay sửa IAM Role, IAM User, Access Key.
- Chỉ dùng 3 role BTC tạo sẵn:
  - `hackathon-bedrock-lambda` → cho Lambda (chọn "Use an existing role").
  - `hackathon-bedrock-agentcore` → cho AgentCore Runtime.
  - `hackathon-bedrock-ec2` → không dùng.
- Các role này **chỉ có quyền** gọi Nova và Titan Embeddings, dùng Guardrails, ghi log CloudWatch. **Không có sẵn quyền DynamoDB hay S3.**
- → **Đã kiểm chứng 28/11 (T8): cấp quyền qua resource-based policy CHẠY ĐƯỢC.** Lambda dùng role BTC đã ghi đọc được DynamoDB (nhờ table policy) và ghi S3, tạo presigned URL được (nhờ bucket policy). Role không có permissions boundary.
  - **Mỗi bảng DynamoDB và mỗi bucket mới đều phải gắn policy cấp quyền cho role.** Script deploy sẽ tự làm việc này.
- Lambda **Function URL công khai** (auth NONE) tạo được → dùng làm API và webhook SePay, không cần API Gateway.
- **CloudFront dùng được.** Bucket S3 mặc định bật Block Public Access → frontend host bằng **S3 private + CloudFront (Origin Access Control)**, không cần IAM role.
- CloudShell có sẵn `python3`, `node`, `npm`, `git`, `sam`, `cdk`; **chưa có `uv` và `agentcore`** → cài bằng `pip3 install --user uv` rồi `uv tool install bedrock-agentcore-starter-toolkit`.
- Bedrock: lần đầu gọi báo *"account is currently being verified"* (28/11). DeepSeek bị role từ chối, đúng như FAQ.

**AgentCore:** deploy bằng `bedrock-agentcore-starter-toolkit` trong CloudShell, với kiểu **`direct_code_deploy`** (kiểu container qua CodeBuild không dùng được):
```
agentcore configure -e agent.py -n <ten_agent> \
  -er arn:aws:iam::<Account ID>:role/hackathon-bedrock-agentcore \
  -dt direct_code_deploy -rt PYTHON_3_12 -dm -r us-east-1 -ni
agentcore deploy
```
Cảnh báo về Observability hay X-Ray khi deploy có thể bỏ qua.

**Giới hạn khác:**
- Không có Marketplace.
- Không dùng Provisioned Throughput hay fine-tuning.
- EC2 chỉ được loại t3/t4g nhỏ. Dù vậy dự án vẫn **không dùng** EC2, RDS, OpenSearch, NAT Gateway hay Load Balancer, vì chúng tính tiền theo giờ.
- Đặt log retention cho CloudWatch ở mức ngắn (3–7 ngày).

### 7.3 SePay (xác nhận tiền về)
- Dịch vụ bên thứ ba theo dõi biến động số dư của tài khoản ngân hàng chủ trọ, gửi webhook (HTTP POST) mỗi khi có giao dịch. Dùng **gói miễn phí**.
- Payload gồm: `id`, `gateway` (ngân hàng), `transactionDate`, `accountNumber`, `code`, `content`, `transferType` ("in"/"out"), `transferAmount`, `referenceCode`. Server phải phản hồi 200 kèm `success=true` trong vòng 30 giây.
- Bắt buộc:
  - Xác thực webhook bằng API key hoặc chữ ký theo tài liệu SePay.
  - **Chống xử lý trùng** theo `id`.
  - Chỉ xử lý giao dịch `transferType = "in"`.
  - Phản hồi ngay, xử lý AI sau (bất đồng bộ) để không quá 30 giây.
- Mỗi hóa đơn có một mã ngắn, duy nhất, không dấu, ví dụ `TRxxxxxx`. Mã này nằm trong nội dung chuyển khoản của VietQR để code khớp được.
- Liên kết một tài khoản ngân hàng thật của thành viên đội, ở ngân hàng SePay hỗ trợ, dùng cho video demo.
- **Không phụ thuộc hoàn toàn vào SePay:** SePay lỗi thì chủ trọ vẫn ghi thu tay theo từng hóa đơn.
- Tài liệu: https://developer.sepay.vn/vi · Bảng giá: https://sepay.vn/bang-gia.html

### 7.4 Cấu trúc thư mục (dự kiến)
```
/web                    Next.js 16 static export (TypeScript, Tailwind)     ✅
  /app/page.tsx         trang giới thiệu + đăng nhập / đăng ký
  /app/app              giao diện chủ trọ (chat + ảnh, bản nháp, tab)
  /app/hoa-don          trang người thuê (?t=token): hóa đơn, VietQR
  /components, /lib     UI (tabs/: mỗi tab một file); api.ts gọi API, types.ts, format.ts
/backend                Toàn bộ backend bằng Python (uv)
  /billing              Hàm tính tiền thuần + kiểm tra chỉ số + mã hóa đơn   ✅
  /app                  Lambda: handler (router), service (nghiệp vụ), agent (Nova + tool),
                        ai (gọi Bedrock + chặn ngân sách), payments (SePay, khớp bằng code),
                        seed (kịch bản tài khoản thử nghiệm), store (DynamoDB/bộ nhớ), files (S3), auth  ✅
  /tests                pytest, dùng Bedrock/S3 giả                         ✅ 141 test (conftest.py + một file mỗi mảng)
  /scripts              benchmark_models.py (T1), dev_server.py (chạy local), tai_khoan_thu.py (tạo tài khoản thử nghiệm) ✅
/infra                  Script chạy trong CloudShell                        ✅ check_permissions.sh, deploy.sh
/demo-data/benchmark    ảnh đồng hồ và biên lai để benchmark
/docs                   slide, hướng dẫn 1 trang, kịch bản video
PROJECT.md              file này
CLAUDE.md               trỏ agent về file này
README.md               README nộp bài (mục 11)                             ✅ còn chỗ [NHÓM XÁC NHẬN]
```

**Chạy ở máy local (không cần AWS):**
1. `backend/`: `uv sync` rồi `uv run python scripts/dev_server.py` → API ở http://localhost:8787. Dữ liệu trong bộ nhớ, **AI GIẢ** theo regex, chỉ để làm giao diện.
2. `web/`: tạo `.env.local` chứa `NEXT_PUBLIC_API_URL=http://localhost:8787`, rồi `npm install` và `npm run dev` → http://localhost:3000.
3. Test: `cd backend && uv run pytest`.

**Sản phẩm (link nộp cho giám khảo):** https://tronhan.vercel.app. Vercel tự deploy mỗi lần push lên `main`. **Phải tắt Git auto-deploy trước 23:59 ngày 03/12.**
**API đang chạy (deploy 28/11):** `https://udfcd7x5bck7iqbewhk4dx3nx40bztzn.lambda-url.us-east-1.on.aws`. Webhook SePay: thêm `/webhooks/sepay` vào cuối URL này.
**AgentCore Runtime:** `arn:aws:bedrock-agentcore:us-east-1:580538967498:runtime/phongtro_agent-xwTdw4F3V2`. Đã thử thật: chat qua AgentCore khoảng 5 giây mỗi câu, khoảng 0,015 cent mỗi lượt gọi Nova Lite.
Bài học từ lần thử thật: Nova bọc câu trả lời trong `<response>` (đã lọc bỏ), và hay tự điền kỳ hiện tại vào tham số tra cứu (đã xử lý ở tool công nợ).

**Deploy (trong CloudShell), theo thứ tự:**
1. `cd ~/momo-tech-2026 && git pull && bash infra/deploy.sh`: tạo DynamoDB, S3, Lambda và API URL.
2. `bash infra/deploy_agentcore.sh`: đưa agent lên AgentCore, cấp quyền cho Lambda, rồi tự chạy lại `deploy.sh`.
3. Các lần sau chỉ sửa code thì: `git pull && bash infra/deploy.sh`. Nếu có sửa `agent.py`, `service.py`... thì chạy thêm `deploy_agentcore.sh`.

Secret nằm ở `~/.phongtro.env` trong CloudShell, không nằm trong repo.

---

## 8. Mô hình dữ liệu (khái niệm)

| Thực thể | Trường chính |
|---|---|
| `ChuTro` | id, tên, số điện thoại, tài khoản ngân hàng nhận tiền (để tạo VietQR) |
| `NhaTro` | id, chuTroId, tên, địa chỉ, `bangGia`, `quyTacLamTron`, ngày chốt sổ |
| `BangGia` | giá phòng mặc định; điện: đồng/số; nước: theo khối **hoặc** theo người; các khoản phí cố định (wifi, rác, xe…) |
| `Phong` | id, nhaTroId, tên ("P3"), giá phòng (ghi đè giá mặc định nếu có), trạng thái |
| `NguoiThue` | id, phongId, tên, số điện thoại, số người ở, ngày vào, ngày ra, tiền cọc |
| `ChiSo` | phongId, kỳ (YYYY-MM), loại (điện/nước), giá trị, ảnh S3, độ tin cậy, nguồn (AI/tay), trạng thái (nháp/đã duyệt) |
| `HoaDon` | id, phongId, kỳ, các dòng tiền, tổng, trạng thái (nháp/đã gửi/đã thu một phần/đã thu), token link công khai |
| `DieuChinh` | hoaDonId, mô tả, số tiền (+/−), câu lệnh gốc của chủ trọ, trạng thái |
| `GiaoDich` | id SePay (khóa chống trùng), ngân hàng, số tài khoản, thời gian, số tiền, nội dung, mã tham chiếu, nguồn (sepay/giả lập/tay), hoaDonId đã khớp, cách khớp (mã hóa đơn/chủ trọ), phân bổ, trạng thái (chưa khớp/đã khớp/bỏ qua) |
| `NhatKy` | ai/hệ thống/người, hành động, dữ liệu trước và sau, thời gian |

**Quy tắc tính tiền** (nằm trong `/billing`, phải có unit test):
- Tiền phòng = giá phòng. Nếu vào hoặc ra giữa kỳ thì tính theo ngày ở (P1).
- Điện = (chỉ số mới − chỉ số cũ) × đơn giá.
- Nước = theo khối (chỉ số mới − cũ) × đơn giá, **hoặc** số người × đơn giá theo người.
- Cộng các khoản phí cố định, cộng hoặc trừ các khoản điều chỉnh đã duyệt, rồi làm tròn theo cấu hình.
- Toàn bộ tính bằng số nguyên VND.

**VietQR:** tạo chuỗi QR theo chuẩn EMVCo/VietQR của NAPAS, gồm mã ngân hàng, số tài khoản, số tiền và nội dung là mã hóa đơn. Cách làm nhanh hơn là dùng dịch vụ ảnh QR công khai như `img.vietqr.io`. **Chưa chốt cách làm.** Nếu dùng dịch vụ ngoài thì phải kiểm tra điều khoản sử dụng.

---

## 9. Tool của agent

Mọi tool ghi dữ liệu đều **tạo bản nháp**, chủ trọ duyệt qua giao diện. Tool đọc dữ liệu trả về số thật từ DB; AI không được tự suy diễn số liệu.

| Tool | Đầu vào | Đầu ra | Ghi chú |
|---|---|---|---|
| `tao_nha_tro` | cấu hình đã trích từ câu chat | bản nháp nhà trọ, phòng, bảng giá | A1 |
| `doc_dong_ho` | ảnh, phongId, loại | chỉ số, độ tin cậy | gọi mô hình đọc ảnh |
| `ghi_chi_so` | phongId, kỳ, loại, giá trị | bản nháp chỉ số và cảnh báo hợp lý | B1, B2 |
| `lap_hoa_don` | nhaTroId, kỳ | các hóa đơn nháp | gọi `/billing` |
| `sua_hoa_don` | hoaDonId, mô tả, số tiền | bản nháp điều chỉnh và phần thay đổi | C2 |
| `soan_tin_nhan` | hoaDonId, giọng văn, mức nhắc | đoạn tin nhắn kèm link | D2 |
| `tra_cuu_cong_no` | nhaTroId, bộ lọc | danh sách nợ và tổng | E1 |
| `tra_cuu_doanh_thu` | nhaTroId, khoảng thời gian | số liệu doanh thu | E1 |
| `cap_nhat_phong` | phòng, số người, tên/SĐT, giá riêng, chỉ số đầu | bản nháp cập nhật phòng | phòng mới phải có chỉ số đầu thì mới ghi chỉ số được |
| `cai_tai_khoan_ngan_hang` | tên ngân hàng, số TK, tên chủ TK | bản nháp tài khoản nhận tiền | danh sách BIN ở `app/ngan_hang.py`; cũng cài được ở tab Tiền về |

### 9.1 Bảo vệ ngân sách 20 USD (chạm 20 USD là tài khoản bị khóa)
- **Tự đo chi phí, vì không xem được Billing:** mỗi lần gọi Bedrock thì ghi `inputTokens` và `outputTokens` vào DB, nhân với bảng giá Nova đặt trong config, cộng dồn theo ngày. Có một trang admin nhỏ hiện tổng chi phí ước tính.
- **Ngân sách nội bộ:** tổng chi phí AI dự kiến cho cả cuộc thi dưới **8 USD**, để dành phần còn lại cho Lambda, AgentCore, S3, CloudWatch và sai số ước tính. **Cầu dao cứng** ở mức 10 USD ước tính.
- Mặc định dùng mô hình nhỏ. Giới hạn `max_tokens`. Thu nhỏ ảnh trước khi gửi cho mô hình.
- Cache theo hash ảnh và hash câu hỏi.
- Rate limit theo phiên và IP. Riêng tài khoản thử nghiệm của giám khảo có quota riêng.
- **Cầu dao:** khi chi phí hoặc số lượt gọi trong ngày vượt ngưỡng, chuyển sang chế độ demo dùng kết quả có sẵn, không để sập.
- Có sẵn các nút "Thử kịch bản mẫu" để giám khảo trải nghiệm nhanh mà ít tốn lượt gọi.

---

## 10. Bảo mật và dữ liệu
- Thông tin xác thực AWS chỉ nằm ở backend, quyền IAM tối thiểu. **Không bao giờ commit secret** (`.env` phải có trong `.gitignore`).
- Link hóa đơn dùng token ngẫu nhiên dài, không đoán được.
- Ảnh lưu trên S3 dạng private, chỉ truy cập qua presigned URL.
- Webhook SePay phải được xác thực và chống trùng (xem 7.3). Endpoint giả lập (D6) **chỉ hoạt động với tài khoản thử nghiệm** (cờ `thu_nghiem`, chỉ đội tạo được bằng script), không thể đánh dấu "đã thu" cho dữ liệu thật.
- Dữ liệu giao dịch ngân hàng đi qua SePay (bên thứ ba). Phải nêu điều này trong README và trong giao diện khi chủ trọ liên kết tài khoản.
- **Chỉ dùng dữ liệu demo tự tạo**: tên giả, số điện thoại giả, ảnh đồng hồ tự chụp. Không dùng dữ liệu người thật. Khai báo điều này trong README.
- Mô hình chạy qua Bedrock, nên dữ liệu không rời khỏi AWS. Đây là luận điểm nên đưa vào slide.

---

## 11. Yêu cầu README nộp bài (checklist)
- [ ] Giới thiệu ngắn, link sản phẩm, tài khoản thử nghiệm
- [ ] Cách chạy ở máy local và cách deploy
- [ ] Công nghệ sử dụng
- [ ] **Tài sản có sẵn** (code, template, boilerplate có từ trước 20/11/2026). Ghi "Không có" nếu không có
- [ ] **Thư viện mã nguồn mở** kèm giấy phép của từng thư viện
- [ ] **Công cụ AI đã dùng**: mô hình chạy trong sản phẩm (Amazon Nova) **và** công cụ AI hỗ trợ lập trình (Claude Code, Kiro nếu có dùng)
- [ ] Nguồn dữ liệu: dữ liệu demo tự tạo, không có dữ liệu cá nhân thật
- [ ] Tài nguyên BTC cung cấp: tài khoản AWS
- [ ] Dịch vụ bên thứ ba: SePay (webhook biến động số dư), kèm phạm vi dữ liệu đi qua dịch vụ này
- [ ] **DeepSeek API (V4.1 Flash)**: ảnh chủ trọ gửi trong chat (đồng hồ điện nước) được gửi tới máy chủ DeepSeek để đọc chỉ số

---

## 12. Kế hoạch demo

**Tài khoản cho giám khảo:** các tài khoản thử nghiệm (`giamkhao1`…) do đội tạo bằng `backend/scripts/tai_khoan_thu.py`, theo kịch bản `co_du_lieu` (6 phòng, 2 kỳ dữ liệu, có sẵn ảnh đồng hồ mẫu) hoặc `trong` (nhà trọ trống). Mật khẩu ghi trong hướng dẫn 1 trang, không ghi vào repo. Lần chạy cuối phải trong khoảng 01/12–03/12 (xem 17.5). Có nút **"Giả lập tiền về"** gồm 4 kiểu: đúng mã, trả thiếu, trả gộp 2 tháng (cần lập hóa đơn tháng này trước), quên ghi nội dung (để chủ trọ khớp tay).

**Kịch bản video (tối đa 3:00):**
| Thời gian | Nội dung |
|---|---|
| 0:00–0:20 | Vấn đề: cuối tháng của chủ trọ |
| 0:20–1:00 | Tạo nhà trọ bằng một câu chat; gửi 3 ảnh đồng hồ kèm tên phòng; AI hỏi lại một ảnh mờ |
| 1:00–1:40 | Sửa hóa đơn bằng câu nói; gửi link QR |
| 1:40–2:30 | Chuyển tiền thật vài nghìn đồng, SePay báo về và hóa đơn tự "Đã thu"; trả gộp 2 tháng được chia đúng; một khoản quên ghi nội dung được chủ trọ khớp tay |
| 2:30–3:00 | *"Ai còn nợ?"*; cảnh báo bất thường; hướng phát triển |

**Slide (tối đa 10 trang):** vấn đề → người dùng → giải pháp → demo (ảnh chụp) → AI hoạt động thế nào → kiến trúc → an toàn và human-in-the-loop → tác động và khả năng mở rộng → lộ trình → đội ngũ.

---

## 13. Lịch thực hiện và việc cần làm
| Ngày | Mục tiêu |
|---|---|
| 28/11 | Chốt tài liệu này. Dựng khung repo, `billing` có test ✅. T8: kiểm tra quyền. T1: benchmark Nova |
| 29/11 | Agent với các tool P0; Lambda API + lưu trữ; deploy bản đầu tiên qua CloudShell |
| 30/11 | Giao diện chủ trọ (chat + ảnh), trang người thuê, VietQR, đối soát biên lai |
| 01/12 | Hoàn thiện, dữ liệu demo, kiểm thử với nhiều ảnh thật; P1 nếu kịp |
| 02/12 | **Khóa tính năng.** Quay video, làm slide, hướng dẫn 1 trang, README |
| 03/12 | Kiểm tra lần cuối, **nộp trước 12:00**, khóa bản deploy |

Việc đang mở:
- **T1:** ✅ Phần văn bản xong 28/11 (xem nhật ký quyết định). Còn phần ảnh: cần ảnh đồng hồ và biên lai thật trong `demo-data/benchmark/`. Lệnh: chạy `backend/scripts/benchmark_models.py` trong CloudShell với Nova Micro, Nova Lite và Nova 2 Lite: 12 câu lệnh tiếng Việt, cộng ảnh đồng hồ và biên lai. Tiêu chí: độ chính xác, gọi tool, chi phí mỗi lượt, độ trễ.
- ~~**T8:**~~ ✅ Xong 28/11 (kết quả ở mục 7.2). Chạy `infra/check_permissions.sh` trong CloudShell để xem role Lambda có ghi được DynamoDB và S3 qua resource policy không, Function URL công khai có được không, và hosting frontend nên dùng gì. **Kết quả quyết định cách lưu trữ.**
- **T9:** trước 15/12/2026, sao lưu code và dữ liệu demo ra ngoài tài khoản Sandbox.
- **T2:** xác nhận credit AWS có trả được tiền mô hình bên thứ ba không; chốt region.
- **T3:** ~~chốt IaC~~ → Đã chốt: deploy bằng script AWS CLI chạy trong CloudShell, dùng role có sẵn. Không dùng CDK/SAM vì chúng tự tạo role. Lambda viết bằng Python.
- **T4:** chốt cách tạo VietQR.
- **T5:** chốt tên sản phẩm.
- **T6:** điền phân công đội (mục 15).
- **T7:** đăng ký SePay; xem giới hạn gói miễn phí, các ngân hàng hỗ trợ, có môi trường thử không, cách xác thực webhook; liên kết tài khoản của một thành viên.

---

## 14. Nhật ký quyết định
| Ngày | Quyết định | Lý do |
|---|---|---|
| 28/11/2026 | Chọn ý tưởng trợ lý tính tiền phòng trọ | Nhu cầu thật, làm kịp 5 ngày, AI làm cốt lõi được |
| 28/11/2026 | Chủ trọ chỉ định phòng cho mỗi ảnh; AI chỉ đọc chỉ số | Đồng hồ các phòng giống nhau, AI không phân biệt được |
| 28/11/2026 | AI không tự tính tiền; code tính, người duyệt | Tránh sai số; đúng tinh thần Human Centered |
| 28/11/2026 | Dùng hạ tầng AWS (tài khoản BTC cấp, 20 USD), hướng tới AgentCore | Theo gợi ý của BTC; được trừ vào credit |
| 28/11/2026 | Không dùng DeepSeek Vision-Exp hay API trực tiếp; không dùng SageMaker | Không trừ credit, rủi ro dữ liệu và độ ổn định, vượt ngân sách |
| 28/11/2026 | Toàn bộ backend (Lambda, agent, billing) viết bằng Python; frontend TypeScript | Agent Strands là Python; dùng chung module `billing` cho cả API lẫn tool của agent, không phải viết hai lần |
| 28/11/2026 | **Đọc ảnh đồng hồ bằng DeepSeek V4.1 Flash** (API ngoài, đội tự trả từ 2 USD có sẵn): định vị `deepseek:flash`, đọc ô `deepseek:flash` + `deepseek:flash-think`. Có ngân sách riêng (1,8 USD), lỗi hoặc hết tiền thì tự chuyển sang bộ Nova (`pro+2lite`). **Biên lai và chat vẫn chỉ dùng Nova** | Benchmark 10 ảnh thật: `ds+ds-think` đúng 3, sai nguy hiểm 0, chụp lại thừa 0 (bộ Nova tốt nhất: đúng 1, sai nguy hiểm 1–2). Đánh đổi: khoảng 11 giây mỗi ảnh (đọc song song nhiều ảnh), và ảnh đồng hồ ra ngoài AWS (không chứa dữ liệu cá nhân, phải khai báo trong README) |
| 28/11/2026 | Số đọc từ ảnh mà nhỏ hơn kỳ trước hoặc tăng vọt thì **không tạo nháp** (chặn đọc sót chữ số); ảnh chưa chắc thì nêu số gợi ý để chủ trọ gõ xác nhận hoặc chụp lại; bản nháp hiện **dải số đã cắt** | Ca 4124 bị cả 2 mô hình đọc thành 412; người xác nhận trong 1 giây thay vì chụp lại mãi |
| 28/11/2026 | **Đọc đồng hồ nhiều bước** (`app/vision.py`): định vị khung số → code cắt/xoay/phóng to → 2 mô hình đọc TỪNG Ô (trắng/đỏ riêng) → khớp mới nhận, lệch/không chắc → yêu cầu chụp lại. Chỉ đọc số trắng, bỏ số đỏ | Benchmark 10 ảnh thật (đọc 1 lần trên cả ảnh): Nova 2 Lite đọc sai mà vẫn tự tin 5/10, Nova Lite 8/10 (đọc nhầm số trên tem kiểm định, thiếu chữ số, lẫn ô đỏ). Yêu cầu của đội: ảnh mờ thì xin chụp lại, không đoán |
| 02/12/2026 | **Đổi mật khẩu, hiện mật khẩu, quên mật khẩu bằng mã khôi phục** (không qua AI). Đăng ký xong hiện MÃ KHÔI PHỤC 12 ký tự một lần (chép / tải về, phải tick "đã lưu" mới vào sổ); quên mật khẩu: tên đăng nhập + mã + mật khẩu mới là vào ngay, cấp mã mới; sai 5 lần khóa 15 phút. Cài đặt: đổi mật khẩu (cần mật khẩu hiện tại), tạo mã mới. Đổi / đặt lại xong thì phiên trên máy khác hết hiệu lực (`mk_doi_luc` trong profile, handler so với lúc cấp token). Tài khoản thử nghiệm KHÔNG đổi được mật khẩu (dùng chung cho giám khảo). Mất cả mật khẩu lẫn mã: đội chạy `scripts/dat_lai_mat_khau.py`. Ô mật khẩu có nút con mắt. Test `tests/test_mat_khau.py` | Người dùng: cách nhanh nhất, khỏi chờ. Không chọn email/SMS: cần dịch vụ ngoài, phải chờ, không kịp trước hạn |
| 02/12/2026 | **Kịch bản tài khoản thử `day_du`** (dùng cho giám khảo): 8 phòng, 4 kỳ trước có chỉ số, hóa đơn, đã thu (tiền mặt / biên lai / trợ lý, ngày nhận rải từng tháng nên Sổ thu có biểu đồ); kỳ trước P2 chưa trả, P5 trả thiếu, P3 có khoản trừ; kỳ này P1, P6, P7 đã chốt số, P1 và P6 đã lập hóa đơn (P1 đã thu), P4 có hóa đơn riêng; P2/P3/P4 chưa chốt và khớp ảnh đồng hồ mẫu; P8 trống (người cũ đã trả phòng, vẫn trong sổ thu); 3 hợp đồng đã duyệt; thông tin chủ trọ giả; 2 bản nháp chờ duyệt + 2 cuộc trò chuyện mẫu. Giữ `co_du_lieu` cho test và benchmark | Người dùng: tài khoản dùng thử có dữ liệu đầy đủ |
| 02/12/2026 | **Duyệt ngay trong chat** (thêm, không thay trang Chờ duyệt): bản nháp của mỗi lượt hiện ngay dưới tin trả lời với nút Duyệt / Bỏ (`NhapPanel` chế độ `gon`); đã xử lý thì ghi một dòng "Đã duyệt / Đã bỏ". Duyệt lập hóa đơn hoặc hóa đơn riêng (ở chat hay ở trang Chờ duyệt) thì thẻ VietQR + "Gửi cho người thuê" + link trang người thuê hiện dưới đúng tin đó (`phien.gan_qr`); `/api/phien/{id}` trả `nhap` kèm `trang_thai` (cho / da_duyet theo khóa `DUYET#` / da_bo). Cài đặt bỏ mục "Người thuê trả tiền" và "Chi phí AI" | Chủ dự án: duyệt ở đâu cũng được, có QR ngay trong chat |
| 02/12/2026 | **Chat chuyển sang DeepSeek V4.1 Flash** (`MODEL_CHAT=deepseek:flash`, mặc định trong config và deploy.sh; đổi qua lại bằng `bash infra/doi_mo_hinh_chat.sh deepseek|nova`). DeepSeek lỗi hoặc hết ngân sách riêng (1,8 USD, dùng chung với đọc ảnh) thì cả lượt tự chuyển Nova Pro. README khai tin nhắn và sổ trọ tóm tắt đi qua DeepSeek | Chủ dự án: Nova hiểu tiếng Việt kém hơn. Đánh đổi: dữ liệu chat ra ngoài AWS; khoảng 0,5 cent mỗi tin nhắn trừ vào key DeepSeek |
| 02/12/2026 | **Hợp đồng: không tự điền ngày, thời hạn, tiền cọc**: lỗi thật: chủ trọ chỉ nhắn "lập hợp đồng cho phòng 2", mô hình tự điền từ 01/12/2026, 12 tháng, cọc 0đ. Chốt chặn trong code (`thieu_thong_tin_hop_dong`, agent.py): trong câu vừa nhắn và 4 câu chủ trọ gần nhất phải có thời hạn khớp ("6 tháng", "sáu tháng", "1 năm", "nửa năm"), ngày bắt đầu khớp ("5/12", "ngày 5", "từ hôm nay", "từ mai"), tiền cọc khớp (số tiền, "cọc 1 tháng" = 1 tháng tiền phòng, hoặc nói rõ "không cọc"); thiếu thì tool trả lỗi bảo mô hình hỏi đúng phần thiếu, không tạo bản nháp. Mô tả tool nói rõ không lấy mặc định hay hợp đồng cũ. Thêm: trả phòng / đổi người thuê của phòng đó còn chờ duyệt thì hợp đồng không lấy tên người CŨ (nối sau bản nháp đó; chỉ có trả phòng thì báo "chưa có người thuê" để hỏi người mới) | Chủ dự án báo |
| 02/12/2026 | **Hợp đồng in bằng Times New Roman, nền trắng**: token `--font-van-ban` = Times New Roman, dự phòng Tinos (next/font, cùng số đo chữ, đủ dấu tiếng Việt, OFL) cho máy không có Times; tiêu đề điều in đậm 700. Khi in: `@page` A4, lề 20/20/20/25 mm; html, body, main, mặt bàn ép nền trắng (trước đây trình duyệt bật "in màu nền" thì in ra mảng màu be quanh nội dung) | Chủ dự án báo |
| 02/12/2026 | **Hợp đồng trong khung chat; trợ lý làm tiếp yêu cầu gốc**: lỗi thật: xin hợp đồng phòng trống → trợ lý hỏi tên người thuê → chủ trọ trả lời → trợ lý chỉ tạo nháp người thuê, quên hợp đồng; hỏi lại "hợp đồng đâu" thì bị chốt chặn nói suông. Sửa: lỗi "chưa có người thuê" chỉ cho mô hình gọi cap_nhat_phong RỒI soan_hop_dong cùng lượt (nối tiếp); luật 15b: chủ trọ trả lời câu hỏi phụ thì làm tiếp yêu cầu gốc; câu dự phòng viết chung (không chỉ về chỉ số). Thẻ `TheHopDong` dưới tin trả lời (lưu `loai` của bản nháp trong lịch sử, `/api/phien/{id}` trả `hop_dong`); hợp đồng sau khi duyệt mang mã của bản nháp (`nhap_id`) nên thẻ luôn mở đúng: chờ duyệt → Xem trước (trang hợp đồng dựng từ bản nháp, nút Duyệt hợp đồng), đã duyệt → Xem và in | Chủ dự án báo |
| 02/12/2026 | **Bản nháp nối tiếp: nhiều việc trong một tin, duyệt một lần**. Trước đây việc sau bị chặn khi việc trước còn chờ duyệt, chủ trọ phải duyệt rồi nhắn lại: (A) chỉ số chờ → lập hóa đơn; (B) tạo nhà trọ chờ → thêm người thuê; (E) người thuê chờ → hợp đồng; (F) lập hóa đơn chờ → ghi thu; (G) ghi thu chờ → trả phòng; và duyệt sai thứ tự thì lỗi (chỉ số đầu → chỉ số mới; bảng giá → số xe). Giờ `Service.noi_tiep(ct, fn, ...)`: thử de_xuat trên dữ liệu thật; bị chặn mà có bản nháp đang chờ thì chép dữ liệu nhà trọ ra MemoryStore (`store.items`, dựng lại MAHD/TOKEN), áp các bản nháp đang chờ, thử lại; được thì giữ đúng các bản THẬT SỰ cần (`phu_thuoc`) và lưu cách soạn lại (`lam_lai`). `duyet_nhap`: duyệt trước các bản cần, rồi SOẠN LẠI trên dữ liệu thật (mã hóa đơn trên bản sao là giả định) và áp dụng; duyệt xong không cascade. `huy_nhap` (Bỏ) bỏ theo dây chuyền. Bản đã duyệt kèm mà bị bấm lại ("Duyệt tất cả") trả `da_duyet_truoc`. Trợ lý: các tool tạo nháp gọi qua `noi_tiep`; luật 16 không còn bảo "duyệt trước rồi nhắn lại". Test `tests/test_noi_tiep.py`; benchmark thêm 2 kịch bản | Chủ dự án: người dùng không phải chat lại nhiều lần |
| 01/12/2026 | **Hợp đồng thuê phòng (in ra ký tay)**: công cụ `soan_hop_dong` → bản nháp `hop_dong` → lưu `HOPDONG#{id}` (chụp lại giá, phí, người thuê, thông tin chủ trọ lúc duyệt); trang `/app/hop-dong?id=` khổ A4, nút In / Lưu PDF (khi in ẩn khung app, giấy phẳng), xóa được; trang phòng có mục Hợp đồng. Điều khoản là MẪU CỐ ĐỊNH trong `web/app/app/hop-dong/page.tsx` (căn cứ BLDS 91/2015/QH13), AI không viết điều khoản; AI chỉ điền ngày bắt đầu, thời hạn, cọc (kiểm tra số cọc có trong câu nhắn), ngày thu tiền; số tiền ghi bằng chữ (`docTien`). Thông tin chủ trọ (CCCD…) nhập ở Cài đặt (`POST /api/chu-tro`), KHÔNG đưa cho AI (test kiểm tra mọi request tới mô hình); người thuê tự ghi CCCD lên bản in. Không gắn với tiền cọc / nhắc hạn / trả cọc (chủ dự án chọn) | Chủ dự án: cho AI làm hợp đồng |
| 01/12/2026 | **Sổ thu** (`/app/so-thu`, menu "Sổ thu"): mọi khoản tiền đã nhận lưu riêng ở `THU#{lúc}#{id}`, CHỈ THÊM: `ghi_thu` ghi một dòng kèm nguồn (tien_mat / bien_lai / tro_ly / chuyen_khoan), hủy ghi thu ghi dòng âm (`huy`); trả phòng xóa hóa đơn nhưng không đụng sổ thu (giữ cả tên người cũ). Chuyển khoản lấy thời điểm tiền về của giao dịch. `GET /api/so-thu?tu=&den=`. Dữ liệu có trước được chép một lần từ `lich_su_thu` của hóa đơn còn lại (cờ `SOTHU#CHEP`; tiền của hóa đơn đã bị xóa trước ngày này không khôi phục được). Trang: lọc (Tháng này / 3 / 6 tháng / Năm nay / Tất cả + từ ngày, đến ngày), 4 con số, biểu đồ cột theo tháng (≤ 62 ngày thì theo ngày, một màu mực, rê / chạm xem số), theo phòng, theo cách trả, bảng từng khoản. Test `tests/test_so_thu.py` | Chủ dự án: cần lưu lại tất cả tiền vào |
| 01/12/2026 | **Trả phòng chỉ khi đã trả đủ, rồi xóa hết hóa đơn của phòng** (thay dòng "chốt hóa đơn người cũ" ngay dưới, theo quyết định của chủ dự án): còn nợ thì bản nháp trả phòng bị từ chối (kiểm tra cả lúc soạn lẫn lúc duyệt; nút Trả phòng bị khóa, ghi số còn nợ). Duyệt thì `_xoa_hoa_don_phong` xóa mọi hóa đơn của phòng (cả hóa đơn riêng) cùng MAHD/TOKEN, khoản cộng/trừ từ kỳ đang thu, bản nháp đang chờ của phòng; chỉ số công tơ GIỮ. Đánh đổi: doanh thu / "đã thu" của các tháng trước giảm theo số hóa đơn bị xóa (không còn lịch sử thu của người cũ) | Chủ dự án: phòng trống làm lại từ đầu |
| 01/12/2026 | **Trả phòng chốt hóa đơn người cũ; sửa "Đã lập 3/2"**: lỗi thật: trả phòng làm hóa đơn chưa trả của người cũ bị tính lại theo phòng trống (mất tên, 1 người, 0 xe) và người mới vào cùng kỳ lập hóa đơn sẽ đè lên. Giờ `_chot_hoa_don_nguoi_cu` chuyển mọi hóa đơn tháng của phòng sang khóa `HD#{kỳ}#{phòng}#C{id}` (`nguoi_cu`), sửa tham chiếu MAHD/TOKEN: giữ nguyên tiền, tên, mã, link; vẫn trong sổ nợ, ghi thu được; người mới có hóa đơn riêng. KHÔNG xóa hóa đơn cũ khi trả phòng (là sổ sách, còn nợ thì phải thu tiếp). Trợ lý tra hóa đơn ưu tiên của người đang ở, có ghi chú khi là của người cũ. Tổng quan: "Đã lập hóa đơn" chỉ đếm phòng đang ở có hóa đơn kỳ này (trước đếm cả hóa đơn của phòng đã trả → 3/2). Test `tests/test_tra_phong_hoa_don.py` | Người dùng báo 3/2, hỏi có xóa hóa đơn cũ không |
| 01/12/2026 | **Ẩn trang Tiền về** khỏi menu (thanh bên, menu "Thêm" trên điện thoại) và bỏ dòng "khoản tiền về chưa biết của phòng nào" ở Tổng quan. File `app/app/tien-ve` và `components/tabs/TienVeTab.tsx` vẫn giữ (Cài đặt dùng `TaiKhoanNhanTien` trong đó); mở lại = thêm lại mục trong `MUC` của `AppShell.tsx` | Bỏ SePay nên trang giao dịch không còn dùng |
| 01/12/2026 | **Bỏ SePay, thay bằng biên lai người thuê gửi** (đổi ngược quyết định 29/11 "bỏ biên lai"): trang hóa đơn người thuê có nút "Tôi đã chuyển khoản, gửi biên lai" (`POST /api/public/bien-lai/upload-url`, `POST /api/public/bien-lai`, xác thực bằng token link hóa đơn, ảnh lưu `{ct}/bien-lai/`, tối đa 5 biên lai mỗi hóa đơn). AI đọc biên lai (`ai.doc_bien_lai`, cùng mô hình định vị của bộ đọc ảnh: DeepSeek, lỗi thì Nova; người dùng đồng ý không cần mô hình AWS, PHẢI khai trong README là ảnh biên lai đi ra ngoài AWS); CODE đối chiếu (`service.bao_chuyen_khoan`): số tiền với số còn nợ, mã hóa đơn trong nội dung, 4 số cuối tài khoản nhận, giao dịch thành công, dấu hiệu chỉnh sửa → bản nháp `bien_lai` kèm cảnh báo; chủ trọ duyệt mới ghi thu (không quá số còn nợ). Một hóa đơn giữ một biên lai chờ (gửi lại thay bản cũ); bỏ nháp thì hết "chờ xác nhận". Cài đặt bỏ mục SePay; trang chủ thay "Tiền về, tự gạch nợ" bằng "Biên lai giả không qua được". Mọi biên lai đã gửi lưu trên hóa đơn (`bien_lai_ds`: khóa ảnh, lúc gửi, số tiền AI đọc); trang chi tiết hóa đơn có khối "Biên lai người thuê gửi" để chủ trọ xem to và đối chiếu tay, cả sau khi duyệt hay bỏ. Webhook SePay vẫn để trong code (không còn hiện ở giao diện). Test `tests/test_bien_lai.py` | Người dùng muốn bỏ SePay (mỗi chủ trọ phải tự cài) |
| 01/12/2026 | **Trang chủ không ngắt dòng giữa từ ghép** (vd "Hóa / đơn"): component `Cau` trong `app/page.tsx` chia câu theo cụm (`|`), mỗi cụm `inline-block` nên chỉ xuống dòng giữa các cụm; cụm dài hơn cả dòng vẫn tự xuống dòng bên trong, không tràn. Áp cho mọi câu trên trang chủ; kiểm tra tự động ở 1536/1280/1024/768/390/360px: không cụm nào bị cắt ngang | Người dùng: câu bị cắt ngang từ |
| 01/12/2026 | **Ảnh minh họa cho "Một tháng thu tiền"**: 3 ảnh do người dùng tạo bằng Gemini (`public/anh/buoc-1..3.jpg`, không có chữ số đọc được) làm nền 3 khung tỉ lệ 4:5; mọi con số đè lên ảnh đều từ ảnh và app thật: ảnh công tơ P3 thật kèm 11718, thẻ bản nháp 11630 → 11718 dùng 88 số, mã VietQR cắt từ ảnh chụp trang người thuê. Alt ghi rõ "ảnh minh họa"; không gọi đó là ảnh khách hàng. Bỏ khối chat dựng lại `KhungChat` | Người dùng muốn ảnh đẹp hơn |
| 01/12/2026 | **Lịch sử chat hiện lại ảnh**: tin của chủ trọ trong phiên lưu thêm khóa S3 của ảnh (`anh`, tối đa 6; ảnh KHÔNG gửi lại cho mô hình), `GET /api/phien/{id}` trả kèm; giao diện hiện ảnh thật qua `AnhS3` (link xem tạm, đã kiểm tra ảnh thuộc nhà trọ), bấm để mở to. Lịch sử cũ trước thay đổi này không có khóa ảnh nên vẫn ghi "(kèm N ảnh)" | Người dùng: mở lại chat chỉ thấy chữ thay cho ảnh |
| 01/12/2026 | **Logo có dấu hình; bỏ "Điện các kỳ trước"**: `DauHinh` (SVG, mái nhà trên hai dòng kẻ sổ = "sổ nhà trọ", tấm mực bo góc, màu theo token, cỡ theo chữ) đứng trước chữ "Trọ Nhàn" ở mọi chỗ dùng `Logo` (bản `sang` cho nền mực); favicon `app/icon.svg` cùng hình, bỏ `favicon.ico` mặc định của Next. Trang chi tiết phòng bỏ bảng lịch sử điện | Người dùng: logo chỉ có chữ; bảng lịch sử điện thừa |
| 01/12/2026 | **Hủy ghi thu** (phòng chưa trả mà sổ ghi đã thu): nút "Hủy ghi thu" trên trang chi tiết hóa đơn (chủ trọ tự bấm, có bước xác nhận) và công cụ trợ lý `huy_ghi_thu` → bản nháp `huy_thu` chờ duyệt. Khoản ghi tay bị trừ (ghi dòng âm vào `lich_su_thu`, giữ dấu vết); khoản từ giao dịch đã khớp thì BỎ KHỚP: tiền trả khỏi mọi hóa đơn giao dịch đã chia vào, giao dịch về "Chưa khớp" (không xóa, khớp lại được), bản nháp cảnh báo rõ là tiền chuyển khoản thật. Không nói tháng thì chỉ xét hóa đơn gần nhất của phòng (không đụng tháng cũ đã trả). Test `tests/test_huy_thu.py`, benchmark thêm 1 kịch bản | Người dùng cần sửa khi ghi nhầm đã thanh toán |
| 01/12/2026 | **Hóa đơn riêng một khoản** (đổi ý so với dòng dưới: quy tắc "AI không tự tính tiền" cấm AI TÍNH, không cấm AI CHÉP số chủ trọ nói): công cụ `tao_hoa_don_rieng` → bản nháp `hoa_don_rieng` chờ duyệt (tiền cọc, phí thu riêng, hóa đơn thử). Code kiểm tra số tiền phải là số chủ trọ viết trong câu (`so_tien_trong_cau`: 10k, 2tr5, 2 triệu, 1.500.000đ; viết bằng chữ thì không kiểm được, vẫn qua duyệt). Lưu ở khóa `HD#{kỳ}#{phòng}#R{id}` (có trong mọi danh sách, tổng nợ, doanh thu; không đè hóa đơn tháng `HD#{kỳ}#{phòng}`), tham chiếu MAHD/TOKEN mang `sk`, ghi thu lưu đúng khóa; có mã TR…, link, QR riêng nên tiền về/SePay tự khớp. Giao diện: `tenHd` hiện tên khoản thay cho tháng; Tổng quan và sổ phòng bỏ hóa đơn riêng khi tìm hóa đơn tháng. Test `tests/test_hoa_don_rieng.py`, benchmark thêm 1 kịch bản | Người dùng cần lập hóa đơn số tiền tùy ý |
| 01/12/2026 | **Chặn ghi số tiền thành chỉ số đồng hồ; webhook SePay theo đúng tài liệu**: lỗi thật "tạo 1 hóa đơn 10k cho phòng 1" → mô hình gọi ghi_chi_so điện P1 = 10 (bị lớp so kỳ trước chặn). Code chặn ghi_chi_so khi số đó đi kèm đơn vị tiền (k, tr, đ…) và câu không nói điện/nước/chỉ số (`la_so_tien_khong_phai_chi_so`); KHÔNG thêm hóa đơn số tiền tùy ý (hóa đơn luôn tính từ bảng giá). Webhook SePay: mọi nhánh trả đúng `{"success": true}` (SePay coi thêm trường là thất bại), so API key bằng `hmac.compare_digest`. Thử SePay 10.000đ: nhà trọ thường 1 phòng giá 10.000đ, nước 0đ/người, chỉ số đầu = chỉ số mới | Người dùng thử SePay |
| 01/12/2026 | **Trang chủ làm lại nội dung**: thêm phần "Một tháng thu tiền, ba lần chạm" (ảnh công tơ P3 thật đọc 11718 → khung chat dựng lại với bản nháp 11630 → 11718, 88 số → ảnh trang người thuê có QR), "Tiền về, tự gạch nợ" (3 giao dịch đã khớp của tài khoản thử, có một khoản trả thiếu), tấm mực cuối kèm 3 lớp an toàn có thật (đọc ảnh 2 lần + so kỳ trước, ảnh mờ thì hỏi lại, tiền do máy tính). Mọi số liệu lấy từ dữ liệu thử nghiệm và mẫu tin của hệ thống, không bịa. Ảnh Tổng quan chụp lại ở 1536×864. Tổng quan: cột phải (thu tiền, việc cần làm) chỉ đứng cạnh sổ phòng từ 1536px, hẹp hơn thì xuống dưới (ở 1280px tên người thuê từng bị cắt) | Người dùng yêu cầu trang chủ hấp dẫn hơn |
| 01/12/2026 | **Trợ lý ghi thu tiền; chặn nhầm "trả tiền" thành "trả phòng"** (lỗi thật: "phòng 3 trả tiền đủ" → bản nháp trả phòng xóa người thuê P3, vì trợ lý KHÔNG có công cụ ghi thu): công cụ mới `ghi_thu_tien` → bản nháp `thu_tien` chờ duyệt; số tiền do code tính (`de_xuat_thu_tien`: bỏ trống = trả đủ mọi khoản còn nợ, có số = chia vào hóa đơn cũ trước, quá số nợ thì báo lỗi); lúc duyệt chỉ thu phần còn nợ (tiền về tự khớp trước đó thì không thu trùng). Code chặn `tra_phong` khi câu chủ trọ không nói dọn đi / trả phòng (`noi_tra_phong`), trả lỗi bảo mô hình dùng `ghi_thu_tien`. Test `tests/test_thu_tien.py`; benchmark thêm 2 kịch bản | Người dùng báo AI hiểu sai câu chat |
| 01/12/2026 | **Trang chủ và đăng nhập rộng hơn; đăng ký nhập mật khẩu 2 lần; dán ảnh vào chat**: trang chủ khung 1320px, chữ hero tới 100px; đăng nhập chia 5:6, cột trái liệt kê 3 bước, form rộng 36rem, ô nhập 56px. Đăng ký có ô "Nhập lại mật khẩu", không khớp thì báo ngay và không gửi. Ô chat nhận ảnh dán (Ctrl+V; chỉ chặn dán mặc định khi bộ nhớ tạm không có chữ) và ảnh kéo thả, chung hàm `themAnh` (tối đa 6 ảnh) | Người dùng yêu cầu |
| 01/12/2026 | **Bố cục ứng dụng lấp đầy màn hình**: thanh bên rộng 288px, tên nhà trọ căn giữa, mục điều hướng chữ to in hoa (theo yêu cầu, ghi waive ở stamp `globals.css`) đặt giữa chiều cao; khung nội dung rộng tới 1440px. Tổng quan: 4 thẻ số liệu, sổ phòng + cột phải (tiến độ thu tiền, việc cần làm) cao hết màn hình. Trợ lý: khung chat và danh sách cao hết màn hình; tin cũ ẩn ghi chú đọc ảnh nội bộ ([Ảnh A1 ...], AI vẫn đọc được), chỉ hiện "(kèm N ảnh)". Phòng: lưới thẻ. Hóa đơn, Tiền về: danh sách trên thẻ giấy + cột tổng kết. Cài đặt: lưới thẻ. Chi tiết phòng: các thẻ, "Người thuê dọn đi" thành thẻ riêng. Chờ duyệt / chưa có hóa đơn: khung trống cao hết màn hình | Người dùng: thanh bên hẹp chữ nhỏ, các trang còn trống nhiều, cần đổi bố cục cả các trang con |
| 01/12/2026 | **Vẽ lại toàn bộ bằng Hallmark, theme Coral** (`/hallmark`, deal 1/3, thay Ink): giấy xám ấm, mặt bàn nỉ (thanh bên, hero, nền chi tiết hóa đơn), bản ghi là giấy cotton có mép sáng (hóa đơn, sổ phòng, thẻ); nút là thẻ in nổi (mực / cotton); chọn kỳ bằng rãnh ép. San hô CHỈ cho con dấu "Đã thu" (cỡ lớn ép mực qua bộ lọc SVG `#ep-muc` trong `layout.tsx`, cỡ nhỏ mực liền), mọi trạng thái khác là viền mực, đỏ chỉ cho lỗi. Chữ: Hanken Grotesk thay General Sans (General Sans không có dấu tiếng Việt), Geist Mono cho con số theo cột. Vân giấy/nỉ: `public/tex/`. Trang chủ hero "Desk": tờ hóa đơn P3 thật của tài khoản thử + tin nhắc đúng mẫu hệ thống; ảnh sản phẩm chụp lại theo Coral. Sweep: `sloplint --kept` + render trang chủ 0 FAIL / 0 REFLEX / 0 WARN, 16/16 link, 55/55 handler; `next build` xanh | Người dùng: "vẽ lại tất cả các trang cho đẹp hơn, có thể thay đổi tất cả" |
| 01/12/2026 | **Redesign đầy đủ bằng skill Hallmark, theme Ink** (`/hallmark`, deal 3/3): giấy trắng, mực không sắc, Epilogue 700/400, IBM Plex Mono cho chỉ số đồng hồ, đường kẻ mảnh, nhãn trạng thái dạng viên; teal CHỈ nghĩa là "đã vào" (đã thu, tiền về), không màu thứ hai, chưa thu là viền rỗng, đỏ chỉ cho lỗi thật. Token ở `web/app/tokens.css` + `base.css` (scaffold của Hallmark), tên lớp cũ (`giay`, `muc`, `bien-700`...) trỏ vào token Ink trong `globals.css` (stamp Hallmark ở đầu file). Dấu ấn: SỔ PHÒNG (danh sách kẻ dòng thay dãy cửa). Bỏ biển số xanh, mặt công tơ, con dấu. Sweep: `sloplint --kept` 0 FAIL / 0 REFLEX / 0 WARN, giữ 16/16 link, 55/55 handler; phần render (`--render --url`, cần `npm i -g puppeteer-core`) trên trang chủ: 0 FAIL / 0 WARN ở 1280×800, 1440×900, 1920×1080 và 375 | Người dùng chê UI cũ xấu, yêu cầu đổi hết bằng Hallmark |
| 01/12/2026 | **Làm lại giao diện theo Hallmark** (github.com/Nutlope/hallmark, bộ quy tắc chống "AI slop"; áp tay, không chạy script của repo): mọi màu qua token riêng trong `app/globals.css` (giấy ngả xanh, 3 mức mực, đường kẻ; xanh biển số chỉ cho nút chính / mục đang chọn; đỏ nợ, xanh lá đã thu, vàng đang chờ), bỏ toàn bộ bảng màu mặc định Tailwind (~330 chỗ); viền focus tức thì, giảm chuyển động, `overflow-x: clip`; bỏ nhãn IN HOA giãn chữ (con dấu, nhãn bản nháp, chữ VietQR), chuỗi nối bằng "·", gạch ngang dài, sọc màu ô số liệu, chấm trạng thái trang trí, khung lồng khung; thanh điều hướng nền trung tính. Trang chủ: hero vừa 1280×800, dưới là câu nhắn thật và ẢNH CHỤP THẬT của sản phẩm (`public/anh/`, dữ liệu thử) thay cho khối 6 ô icon | Người dùng muốn UI đẹp nhất, không "có AI quá" |
| 01/12/2026 | **Xóa thông tin người thuê**: `cap_nhat_phong` nhận `tra_phong` (người thuê dọn đi: xóa tên, SĐT, số người, số xe; phòng thành trống; chỉ số và hóa đơn cũ GIỮ NGUYÊN, còn nợ thì cảnh báo và vẫn thu tiếp) và `xoa: [sdt, gia_phong]`. `tra_phong` + `ten_nguoi_thue` mới = đổi người thuê trong một bản nháp. Nút "Trả phòng" ở trang phòng (`POST /api/phong/{ma}/tra-phong`, không qua AI, có hỏi xác nhận) | Trước đây chỉ thêm / sửa được, không xóa được (giá trị rỗng bị bỏ qua) |
| 01/12/2026 | **Quy tắc chữ trên giao diện**: mọi nhãn / dòng đứng riêng viết hoa chữ đầu ("Chưa chốt", "Không nợ", "Nợ 2.873.000đ"), giữa câu viết thường; chữ IN HOA chỉ cho vật thể mô phỏng (logo, biển phòng P1, con dấu ĐÃ THU). Kỳ: `tenKy` "Tháng 11/2026" khi đứng đầu, `kyThuong` "tháng 11/2026" giữa câu (không dùng `.toLowerCase()`). Ngày giờ `ngayGio` "05/10/2026 09:00"; chi phí `usd` "0,04 USD"; chỉ số đồng hồ không chấm ngăn nghìn. Ô "Đã thu" trên Tổng quan tính theo KỲ ĐANG THU. Lý do hiển thị cho chủ trọ không chứa lời dặn AI. Bố cục: lưới luôn `grid-cols-1` + `min-w-0` để bảng không đẩy tràn trên điện thoại | Rà soát toàn bộ UI 01/12 bằng ảnh chụp 1280×800 và 390×844: "Kỳ thu tháng 11" nhưng "Đã thu tháng 12"; nhãn viết thường/IN HOA tùy tiện; con dấu hiện 2 lần, tên bị bẻ chữ, bảng tràn trên điện thoại |
| 01/12/2026 | **Bỏ trang Chốt số**: chốt số bằng cách gửi ảnh công tơ (hoặc gõ "điện phòng 1 là 1500") trong Trợ lý; mọi đường dẫn cũ trỏ về Trợ lý. API `/api/chi-so` (gõ số không qua AI) vẫn giữ nhưng giao diện không dùng. **Tổng quan** tính theo hóa đơn KỲ ĐANG THU: cửa phòng hiện "HĐ x · đã thu / chưa thu", ô "Hóa đơn tháng N: đã lập/đang ở", việc cần làm có "đã đủ số, chưa lập hóa đơn"; dữ liệu tự tải lại khi mở Tổng quan và khi quay lại tab | Chủ trọ muốn chụp gửi thẳng vào chat. Tổng quan trước đây chỉ biết "chưa chốt / dự kiến", không thấy hóa đơn đã lập nên lệch với trang Hóa đơn |
| 01/12/2026 | **"Kỳ hiện tại" = KỲ ĐANG THU, không phải tháng theo lịch** (`ky.ky_thu`): ngày 1–15 thuộc kỳ tháng TRƯỚC, từ ngày 16 là kỳ tháng này (`NGAY_CUOI_THU_KY_TRUOC = 15`). Vẫn cho ghi vào tháng theo lịch nếu chủ trọ nói rõ (vd đầu tháng 12 nói "tháng 12"); không cho ghi tháng sau đó. Prompt nói rõ "tháng này" = kỳ đang thu, "tháng trước" = kỳ trước nó. Dữ liệu đã ghi nhầm vào kỳ tháng 12: `scripts/chuyen_ky.py` | Chủ trọ chốt số và thu tiền cuối tháng / đầu tháng sau cho tháng vừa qua (30/11 hay 01/12 đều là thu tháng 11). Trước đây 01/12 bị coi là kỳ tháng 12 → hóa đơn sai tháng, mốc chỉ số lệch |
| 01/12/2026 | **Nhiều cuộc trò chuyện (phiên) như ChatGPT** (`app/phien.py`, khóa `CT#ct / PHIEN#id`): nút "Cuộc trò chuyện mới", danh sách cuộc trò chuyện (cột trái trên máy tính, nút "Lịch sử" trên điện thoại), xóa từng cuộc. AI chỉ nhớ lịch sử của phiên đang mở. API `GET /api/phien`, `GET /api/phien/{id}`, `POST /api/phien/{id}/xoa`; `POST /api/chat` nhận/trả `phien`. Giữ 30 phiên × 100 tin; lịch sử cũ `CHAT` tự chuyển thành phiên "Trò chuyện trước đây" | Lỗi thật 01/12: Nova chép câu sai trong lịch sử chung ("chỉ số điện P1 chưa có") — mở cuộc trò chuyện mới là cách gỡ; chủ trọ cũng muốn tách việc theo từng cuộc |
| 01/12/2026 | **Chat chạy được bằng DeepSeek V4.1 Flash** (`MODEL_CHAT=deepseek:flash`): `app/deepseek.py` dịch tool của Converse sang function calling kiểu OpenAI và ngược lại; DeepSeek lỗi / hết ngân sách riêng (1,8 USD, dùng chung với đọc ảnh) thì cả lượt tự chuyển sang Nova Pro (`CHAT_DU_PHONG`). Số điện thoại người thuê không bao giờ đưa cho AI. **Mặc định vẫn Nova Pro**; đội chọn sau khi chạy `benchmark_chat.py` so hai mô hình | Lỗi thật 01/12: Nova Pro trả lời "chỉ số điện P1 chưa có" cho câu "thêm thông tin người ở phòng 1" và lặp y hệt ở lượt sau. Đánh đổi: dữ liệu chat (tên người thuê, tiền nợ) ra khỏi AWS, phải khai báo trong README; ~0,5 cent/tin nhắn trừ vào key DeepSeek |
| 30/11/2026 | **Mã VietQR hiện thẳng trong chat và ngay sau khi duyệt lập hóa đơn** (`web/components/TheQR.tsx`, có nút tải ảnh QR để gửi Zalo). Chuỗi QR do code tạo trong trình duyệt (`lib/vietqr.ts`, EMVCo/NAPAS, không dùng `img.vietqr.io`), nội dung chuyển khoản = mã hóa đơn. Agent trả `qr: [ma_hd]` khi gọi `xem_hoa_don` (lưu cả vào lịch sử chat); `duyet_nhap` lập hóa đơn trả `hoa_don: [ma_hd]`. Mọi link ngoài trang của hệ thống trong câu trả lời bị gỡ (`bo_link_la`) | Lỗi thật: mô hình tự chế link `pay.tpbank.com` với nội dung "P1 2026-11" (không phải mã hóa đơn → tiền về không tự khớp) |
| 30/11/2026 | **Phí cố định có 3 cách tính: theo phòng / theo người / theo số lượng** (`tinh_theo`, vd Gửi xe 100.000đ/chiếc; số lượng khai riêng từng phòng ở `phong.so_luong_phi`, thiếu = 0 và có cảnh báo khi lập hóa đơn). Thêm tool `sua_bang_gia` (sửa một phần bảng giá, thêm/sửa/bỏ phí) thay vì phải thiết lập lại nhà trọ. Ngoài điện/nước, phí do chủ trọ tự đặt: mô hình ghi `don_vi` đúng như chủ trọ nói và **code suy cách tính từ đơn vị** ("người" → theo người, "phòng"/"tháng" → theo phòng, đơn vị đếm như chiếc/xe/cái/con → theo số lượng), không tin `tinh_theo` mô hình điền; khớp tên phí theo từ ("xe máy" → "Gửi xe máy", không nhầm "Gửi xe đạp"; mơ hồ thì hỏi lại) | Chủ trọ thật thu tiền xe theo số chiếc; trước đây chỉ có phí cố định theo phòng hoặc theo người. Dữ liệu cũ (`theo_nguoi`) vẫn đọc được |
| 30/11/2026 | **Rà soát logic toàn hệ thống** (`tests/test_ra_soat.py`): kỳ do AI điền phải đúng YYYY-MM và không ở tương lai; chỉ số đầu đang chờ duyệt vẫn ghi được số mới (duyệt chỉ số đầu trước); số giảm bị từ chối (kể cả gõ tay); số khác cho cùng ô thay nháp cũ; `lap_hoa_don` nhận `phong`, không lập lại / không ghi đè hóa đơn đã thu, không tạo 2 nháp cùng kỳ; khoản cộng/trừ vào hóa đơn đã thu đủ chuyển sang kỳ sau; khóa chống duyệt 2 lần; chặn thu tiền mặt 2 lần; ghi chú lịch sử dùng tên việc tiếng Việt (không tên hàm); câu trả lời lộ nội bộ chỉ cắt phần lộ / viết lại 1 lần; `/api/chi-so` cho số tự gõ (không qua AI, không cảnh báo thì áp dụng luôn); cache chỉ số theo yêu cầu (`Service.phien`); quota 250 lượt/ngày | Lỗi thật: "lập hóa đơn phòng 2" bị thay bằng "Em chưa làm được yêu cầu này"; khoản trừ vào hóa đơn đã thu mất âm thầm; /api/state đọc ~300 lần DynamoDB |
| 30/11/2026 | **Chat chuyển sang Nova Pro (`us.amazon.nova-pro-v1:0`)**; agent nhận "sổ trọ hiện tại" mỗi lượt (`app/ngu_canh.py`: điện + nước, mốc/chỉ số đầu, cộng trừ, hóa đơn dự kiến, bản nháp chờ, tiền về chưa khớp), thêm tool `xem_phong/xem_ban_nhap/xem_giao_dich/xem_hoa_don_ky`, nhớ 10 lượt kèm tóm tắt việc đã làm, chặn câu hứa "sẽ ghi" không gọi tool, chặn nháp chỉ số trùng | `scripts/benchmark_chat.py` (9 kịch bản nhiều lượt dựng từ lỗi thật): Nova Pro 9/9 (3,5s), Nova 2 Lite 6/9. Chi phí ước tính ~0,5 cent/tin nhắn |
| 28/11/2026 | ~~Chốt Nova 2 Lite (`us.amazon.nova-2-lite-v1:0`) cho chat~~ (thay bằng Nova Pro 30/11) | Benchmark T1, 12 câu lệnh tiếng Việt: Nova 2 Lite 12/12 (0,69s), Micro 12/12 (0,70s), Lite 9/12 (bỏ sót lệnh trừ tiền và nhắc nợ, hay trả lời tiếng Anh). Phần đọc ảnh chưa benchmark vì chưa có ảnh |
| 28/11/2026 | **Bỏ DeepSeek, chỉ dùng Amazon Nova** | Theo FAQ BTC: role của Lambda và AgentCore chỉ được gọi Nova và Titan; Marketplace bị chặn |
| 28/11/2026 | Làm việc với AWS qua CloudShell; region `us-east-1`; deploy bằng script CLI với các role BTC tạo sẵn | Sandbox không cấp access key, không cho tạo role; chỉ cho dùng us-east-1 và ap-southeast-1 |
| 28/11/2026 | Agent không đọc ghi DB trực tiếp; tool gọi về API nội bộ của Lambda | Role AgentCore chỉ có quyền gọi Nova |
| 28/11/2026 | Tự đo chi phí AI trong app, ngân sách AI dưới 8 USD, cầu dao ở 10 USD | Chạm 20 USD là tài khoản bị khóa, và không xem được Billing |
| 28/11/2026 | Lưu trữ: DynamoDB + S3, cấp quyền bằng resource policy. API: Lambda Function URL. Frontend: Next.js static export (sau đó chốt host trên Vercel, xem dòng dưới) | Đã kiểm chứng bằng `check_permissions.sh`; không cần tạo IAM role |
| 28/11/2026 | ~~Agent chạy trong Lambda~~ → **Agent chạy trên AgentCore Runtime**, Lambda gọi qua resource-based policy, tự chạy trong Lambda nếu AgentCore lỗi | BTC gửi tài liệu AgentCore; AgentCore Runtime hỗ trợ resource-based policy (đã tra tài liệu AWS), cùng cách đã kiểm chứng với DynamoDB và S3 |
| 28/11/2026 | Frontend: Next.js static export, deploy trên **Vercel** (kết nối repo GitHub) | Mỗi lần push là tự cập nhật, nhanh hơn build trong CloudShell. **Phải tắt tự deploy trước 23:59 ngày 03/12** |
| 28/11/2026 | ~~Nút "Dùng thử" tạo cho mỗi giám khảo một nhà trọ demo riêng (6 phòng, 2 kỳ dữ liệu giả); giới hạn 300 tài khoản demo, 80 lượt AI/ngày/nhà trọ~~ (29/11: thay bằng tài khoản thử nghiệm, xem dòng bên dưới) | Các giám khảo không giẫm lên dữ liệu của nhau; vẫn giữ được ngân sách |
| 28/11/2026 | Ảnh được đọc trước bằng mô hình thị giác (1 lần, có cache); agent chỉ nhận kết quả dạng chữ. Frontend thu nhỏ ảnh còn ≤1600px trước khi tải lên | Giảm token, giảm chi phí, agent đơn giản hơn |
| 28/11/2026 | VietQR: dùng ảnh QR từ `img.vietqr.io` (T4) | Nhanh nhất; cần kiểm tra điều khoản sử dụng trước khi nộp |
| 28/11/2026 | Tên tạm trên giao diện: **"Trọ Nhàn"** (T5 vẫn mở) | Cần một tên để hiển thị; đổi được ở `web/app/layout.tsx` và `web/app/page.tsx` |
| 28/11/2026 | Dùng SePay để xác nhận tiền về. Code khớp trước, AI xử lý ca khó; biên lai được đối chiếu với giao dịch thật; có nút giả lập cho giám khảo | Có nguồn xác nhận tiền thật, cảnh báo biên lai giả đáng tin hơn, AI vẫn giữ vai trò cốt lõi |
| 29/11/2026 | **Khớp tiền về chỉ bằng code; bỏ AI khớp và bỏ biên lai.** Nhiều mã → chia từ kỳ cũ trước; không có mã → chủ trọ khớp tay hoặc bỏ qua | VietQR điền sẵn mã hóa đơn nên code khớp gần hết; SePay báo tiền thật nên biên lai thừa. Webhook không còn gọi AI (đáp ứng giới hạn 30 giây). Đánh đổi: mất tính năng cảnh báo biên lai giả (chủ đề Chống lừa đảo) |
| 29/11/2026 | **Bỏ nút "Dùng thử" và nhà trọ demo công khai.** Trang chủ chỉ còn Đăng nhập / Đăng ký (nhà trọ trống). Đội tạo tài khoản thử nghiệm có mật khẩu bằng script CloudShell, theo kịch bản dữ liệu (`trong`, `co_du_lieu`), làm mới được. Giả lập tiền về chỉ cho tài khoản thử nghiệm | Demo không có mật khẩu: thoát ra hoặc đổi máy là mất đường vào. Vẫn cần giám khảo thử trọn luồng (kể cả tiền về khi chưa có SePay) mà không để giao dịch giả lẫn vào dữ liệu thật. Đánh đổi: vẫn giữ code dựng dữ liệu; sau 03/12 không làm mới được |
| 29/11/2026 | **Tài khoản thật tự thiết lập được:** (1) cài tài khoản ngân hàng nhận tiền qua chat (bản nháp) hoặc form ở tab Tiền về; (2) phòng mới có chỉ số đầu = chưa có, ghi chỉ số khi chưa có chỉ số đầu thì bị từ chối và AI hỏi chủ trọ | Trước đó tài khoản tự đăng ký không có mã VietQR (không có chỗ nhập ngân hàng), và chỉ số đầu mặc định 0 khiến hóa đơn tháng đầu tính cả số trên đồng hồ (vd 12.268 số điện) |

---

## 15. Đội ngũ và phân công
| Thành viên | Vai trò | Phụ trách |
|---|---|---|
| (Trưởng nhóm) | | |
| | | |
| | | |

---

## 16. Hướng dẫn cho AI agent làm việc trên repo
- Đọc toàn bộ file này trước khi làm. Tuân thủ mục 4 (nguyên tắc) và mục 2.4 (luật cuộc thi).
- Không thêm tính năng ngoài danh sách ở mục 5 khi chưa có người trong đội đồng ý. Làm hết P0 trước rồi mới làm P1.
- Mọi logic tính tiền đặt trong `/billing` và phải có unit test.
- Không commit secret. Không dùng dữ liệu cá nhân thật.
- Không thêm dịch vụ AWS tính tiền theo giờ.
- Khi thêm thư viện mã nguồn mở, cập nhật danh sách thư viện và giấy phép cho README (mục 11).
- **Sau 23:59:59 ngày 03/12/2026, không sửa code, không deploy.**
- Khi một quyết định thay đổi, cập nhật mục 13 và mục 14 của file này.

---

## 17. BÀN GIAO (đọc trước tiên) — 28/11/2026

### 17.1 Hiện trạng
| Phần | Trạng thái | Ở đâu |
|---|---|---|
| Giao diện | Chạy trên Vercel, tự deploy khi push `main` | https://tronhan.vercel.app · code `web/` |
| API (Lambda) | Chạy | `https://udfcd7x5bck7iqbewhk4dx3nx40bztzn.lambda-url.us-east-1.on.aws` · code `backend/app/handler.py` |
| Agent | Chạy trên AgentCore Runtime `phongtro_agent` (Lambda gọi sang, lỗi thì tự chạy trong Lambda) | `backend/agentcore_app.py`, `backend/app/agent.py` |
| Đọc ảnh đồng hồ | DeepSeek V4.1 Flash (2 lần đọc + đối chiếu), dự phòng Nova | `backend/app/vision.py`, `backend/app/deepseek.py` |
| Dữ liệu | DynamoDB `phongtro-data`, S3 `phongtro-anh-580538967498` | |
| Commit cuối | `bb20fad` — **chưa chắc đã deploy lên AWS**: chạy lại `bash infra/deploy_agentcore.sh` cho chắc | |

**Lỗi đã biết:** đội đã thấy "còn rất nhiều lỗi" nhưng CHƯA liệt kê. Người bàn giao hãy ghi vào bảng dưới trước khi giao:

| # | Lỗi | Cách tái hiện | Mức độ |
|---|---|---|---|
| 1 | | | |

**Những phần CHƯA từng được kiểm thử trên AWS thật** (chỉ có test bằng mô hình/S3 giả):
- Đăng ký / đăng nhập tài khoản thật (`/api/dang-ky`, `/api/dang-nhap`).
- Webhook SePay thật (chưa đăng ký SePay — việc T7). Mới chỉ thử nút "Giả lập tiền về".
- Quét mã VietQR bằng app ngân hàng thật (mã tự tạo theo chuẩn EMVCo, CRC đã kiểm đúng giá trị chuẩn, nhưng chưa quét thử).
- Chạy agent trong Lambda khi AgentCore lỗi (đường dự phòng), kể cả Pillow đóng gói cho Lambda.
- Giao diện điện thoại: mới xem qua ảnh chụp Playwright ở máy local, chưa thử trên điện thoại thật.

### 17.2 Quyền truy cập cần bàn giao (KHÔNG gửi qua chat/repo)
- **AWS:** đăng nhập console bằng IAM user `Hackathon-011` (BTC cấp). Không có access key → **mọi thao tác AWS làm trong CloudShell** (us-east-1).
- **GitHub:** repo private `qnguyenle075/momo-tech-2026`. Người mới cần được mời làm collaborator; CloudShell đang dùng token chỉ-đọc của chủ repo (lưu bởi `git config credential.helper store`). Người mới nên tạo token riêng nếu dùng CloudShell khác.
- **Vercel:** project nối với repo, biến môi trường `NEXT_PUBLIC_API_URL` = URL API ở trên. Cần mời người mới vào project Vercel.
- **Secret** chỉ nằm ở `~/.phongtro.env` trong CloudShell của tài khoản `Hackathon-011`: `AUTH_SECRET`, `DEEPSEEK_API_KEY`, `SEPAY_API_KEY` (trống), `PUBLIC_WEB_URL`, các `MODEL_*`. Đổi `AUTH_SECRET` = mọi phiên đăng nhập hết hạn.
- **DeepSeek:** API key của đội (còn ~2 USD; hệ thống tự dừng DeepSeek ở 1,8 USD và chuyển sang Nova). Nhập lại bằng `bash infra/cau_hinh_deepseek.sh`.

### 17.3 Quy trình làm việc
1. Sửa code ở máy → `cd backend && uv run pytest` (phải xanh) → `cd web && npx tsc --noEmit && npx eslint .`
2. Push lên `main` → Vercel tự cập nhật giao diện.
3. CloudShell: `cd ~/momo-tech-2026 && git pull && bash infra/deploy_agentcore.sh` (deploy agent + tự chạy `deploy.sh` cho Lambda). Chỉ sửa giao diện thì không cần bước này.
4. Thử trên link Vercel, đăng nhập bằng một tài khoản thử nghiệm.
- **Tạo / làm mới tài khoản thử nghiệm** (CloudShell): `cd ~/momo-tech-2026/backend && TABLE_NAME=phongtro-data python3 scripts/tai_khoan_thu.py --ten giamkhao1 --kich-ban day_du`. Kịch bản: `day_du` (đủ mọi chức năng, dùng cho giám khảo), `co_du_lieu`, `trong`. Tạo mới thì script in mật khẩu (chỉ in một lần); chạy lại với tên đã có thì xóa dữ liệu và điền lại, mật khẩu giữ nguyên. Script từ chối tài khoản không phải thử nghiệm. Mật khẩu 12 ký tự, đã bỏ các ký tự dễ nhầm (l, i, o, 0, 1).
  - **Lần đầu chạy trên DynamoDB thật, thử trước bằng một tên bỏ đi** (ví dụ `thu_khoi_dong`): chạy 2 lần (tạo rồi làm mới), đăng nhập xem dữ liệu, rồi mới tạo tài khoản giám khảo.
  - Tạo **mỗi giám khảo một tài khoản** (`giamkhao1`…`giamkhaoN`) để không giẫm lên dữ liệu của nhau.
- Ở máy local, `dev_server.py` tự tạo 2 tài khoản thử nghiệm `thu_du_lieu` và `thu_trong`, in mật khẩu khi khởi động.
- Làm giao diện không cần AWS: `cd backend && uv run python scripts/dev_server.py` + `web/.env.local` chứa `NEXT_PUBLIC_API_URL=http://localhost:8787` + `npm run dev`. AI ở chế độ này là **AI GIẢ** (regex), chỉ để làm UI.
- Đo mô hình: `python3 scripts/benchmark_models.py --chi-anh --presets ds+ds-think` (trong CloudShell, cần `export DEEPSEEK_API_KEY`). 10 ảnh đồng hồ thật + đáp án ở `demo-data/benchmark/` và `backend/scripts/benchmark_cases.json`.
- **Tìm lỗi chat chỉ xảy ra trên tài khoản thật** (benchmark vẫn đạt): mỗi lượt chat lưu dấu vết ở `CT#<ct> / DAUVET` (8 lượt gần nhất: tin gửi AI, câu trả lời thô từng vòng, tool + kết quả, bộ chặn nào can thiệp, system prompt lượt cuối). Xem: `python3 scripts/xem_dau_vet.py <tên đăng nhập> [--lich-su] [--system]`. Chạy lại một câu trên bản sao dữ liệu (không đụng dữ liệu thật): `--chay-lai "câu" [--bo-lich-su] [--model deepseek:flash]`. Chủ trọ tự xóa lịch sử chat bằng nút "Xóa trò chuyện" (`POST /api/chat/xoa`).

### 17.4 Bẫy đã gặp — đừng giẫm lại
**Sandbox AWS (FAQ của BTC):**
- Chạm **20 USD là tài khoản bị KHÓA**, và **không xem được Billing**. Chi phí tự đếm trong DynamoDB (`USAGE/TOTAL` cho AWS, `USAGE/DEEPSEEK` riêng). Xem nhanh: `GET /api/chi-phi`. Đến 28/11 mới dùng khoảng 0,04 USD.
- **15/12/2026 toàn bộ tài nguyên bị xóa** → sao lưu trước (T9).
- Không tạo được IAM role / access key; chỉ dùng role `hackathon-bedrock-lambda` và `hackathon-bedrock-agentcore`, và 2 role này chỉ gọi được Nova. Quyền DynamoDB/S3/gọi AgentCore được cấp bằng **resource-based policy** (đã có trong script). Tạo bảng/bucket mới thì phải gắn policy tương tự.
- Chỉ dùng được `us-east-1` và `ap-southeast-1`. Gọi Nova bằng inference profile `us.amazon.nova-...`.

**CloudShell và script:**
- Python của CloudShell nằm trong virtualenv → `pip3 install --user` báo lỗi; dùng `pip3 install` thường.
- Script dùng `set -euo pipefail`: lệnh dạng `x | head` có thể làm thoát cả script.
- `agentcore deploy` phải có `--auto-update-on-conflict` (thư mục build bị làm mới mỗi lần).
- Cảnh báo Observability/X-Ray/`application-signals` và xung đột phiên bản `aws-sam-cli` khi deploy: **bỏ qua được**.
- Lambda đóng gói kèm boto3 mới (để có client `bedrock-agentcore`) và Pillow bản Linux x86_64 → zip khoảng 17 MB là bình thường.

**Máy Windows:**
- Console mặc định cp1252 → script in tiếng Việt phải `sys.stdout.reconfigure(encoding="utf-8")`.
- Đừng dán đoạn Python chứa tiếng Việt qua heredoc của Git Bash (bị hỏng ký tự) → sửa file trực tiếp.
- Extension trình duyệt (Bitdefender…) chèn thuộc tính `bis_skin_checked` → Next.js báo hydration error ở chế độ dev; không phải lỗi code.

**Mô hình AI (đều gặp thật trên AWS):**
- Nova bọc câu trả lời trong `<response>` và chèn `<thinking>` → đã lọc ở `bo_the_suy_nghi`.
- Nova Lite hay trả lời tiếng Anh, bỏ sót lệnh → đã chuyển chat sang **Nova 2 Lite**.
- Nova hay **tự điền kỳ hiện tại** vào tham số tra cứu → tool công nợ và xem hóa đơn đã tự xử lý.
- Nova từng **nói "đã trừ tiền" mà không gọi tool** → có chốt chặn `_NOI_DA_LAM` (bắt làm lại) và `_LO_NOI_BO` (không lộ tên tool cho chủ trọ).
- Đọc đồng hồ: mọi mô hình hay **bỏ sót chữ số trắng cuối**, đọc nhầm số trên tem kiểm định, lẫn ô đỏ. Không được tin một lần đọc. Pipeline hiện tại: định vị → cắt → 2 lần đọc từng ô → đối chiếu → kiểm tra với kỳ trước. **Đừng gỡ các lớp kiểm tra này.**
- Kết quả benchmark đầy đủ: mục 14 (nhật ký quyết định).

**Test:**
- Bedrock giả trả phản hồi theo thứ tự → test nhiều ảnh phải đặt `app.agent.so_luong_song_song = 1`.
- Ảnh trong test phải là JPEG thật (`tests/fakes.anh_jpeg()`) vì bước cắt ảnh dùng Pillow.

### 17.5 Việc còn lại trước hạn nộp 23:59:59 03/12/2026
1. Sửa các lỗi ở bảng 17.1.
2. SePay thật (T7) — cần cho cảnh quay video chuyển tiền thật.
3. README nộp bài (checklist mục 11, nhớ khai báo DeepSeek và SePay).
4. Slide ≤ 10 trang PDF, hướng dẫn 1 trang A4 PDF (có link + cách dùng thử), video ≤ 3 phút MP4.
5. **Trước 23:59 ngày 03/12:** tắt Git auto-deploy trên Vercel; không chạy lại script deploy nào nữa (luật cuộc thi).
6. Trước 15/12: sao lưu code và dữ liệu (T9).
7. Tạo / làm mới tài khoản giám khảo lần cuối **trong khoảng 01/12 đến 23:59 ngày 03/12** (sau khi sang tháng 12): kịch bản `co_du_lieu` lấy 2 kỳ trước tính từ tháng lúc chạy script, chạy ở tháng 11 thì giám khảo sẽ thấy kỳ 12 mà dữ liệu chỉ có tháng 9 và 10. Sau 03/12 không chạy `tai_khoan_thu.py` nữa.

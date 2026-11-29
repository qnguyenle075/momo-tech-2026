# Khớp tiền về SePay bằng code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tiền về được khớp với hóa đơn hoàn toàn bằng code (theo mã `TRxxxxxx`, kể cả nhiều mã), chủ trọ khớp tay giao dịch thiếu mã; bỏ AI khỏi luồng tiền và bỏ tính năng biên lai.

**Architecture:** Một hàm thuần `billing.phan_bo_tien` chia tiền cho danh sách hóa đơn; `Service` dùng nó cho cả khớp tự động (`xu_ly_giao_dich`) và khớp tay (`khop_tay`). Handler thêm 2 API cho giao dịch, đổi kiểu giả lập, xóa API biên lai. Frontend bỏ phần biên lai và thêm nút khớp tay ở tab Tiền về.

**Tech Stack:** Python 3.12 (uv, pytest), Next.js + TypeScript + Tailwind, lucide-react.

**Spec:** `docs/superpowers/specs/2026-11-29-sepay-khop-bang-code-design.md`

## Global Constraints

- Mọi phép chia/cộng trừ tiền nằm trong `backend/billing/`, hàm thuần, số nguyên VND, có test.
- Không sửa `backend/app/vision.py` (prompt đọc đồng hồ đã benchmark) và không gỡ lớp kiểm tra đọc đồng hồ nào.
- Luồng tiền về và webhook SePay không được gọi AI.
- Phải xanh trước khi push: `cd backend && uv run pytest` và `cd web && npx tsc --noEmit && npx eslint .`.
- Làm trên nhánh riêng (không commit thẳng `main` — push `main` là Vercel tự deploy).
- Không commit secret, không dùng dữ liệu cá nhân thật.

## Review Focus

1. SePay gửi lại (retry) một giao dịch đã khớp tay hoặc đã bỏ qua → không ghi thu lần hai, trạng thái giữ nguyên. (Task 2)
2. Nội dung chứa mã hóa đơn của nhà trọ KHÁC → bỏ qua mã đó, không ghi thu chéo. (Task 2)
3. Tiền về cho hóa đơn đã thu đủ → không ghi thu, giao dịch "chua_khop" kèm ghi chú để chủ trọ xử lý (hoàn tiền / khớp tay). (Task 2)
4. Khớp tay hai lần, hoặc khớp tay giao dịch đã bỏ qua → báo lỗi, không ghi thu. (Task 2)
5. Trả gộp mà tổng tiền lớn hơn tổng nợ các mã → mỗi hóa đơn chỉ nhận đến số còn nợ, phần dư ghi "Trả thừa". (Task 1, Task 2)

---

### Task 0: Nhánh làm việc

- [ ] **Step 1:** `git checkout -b sepay-khop-bang-code`
- [ ] **Step 2:** `cd backend && uv run pytest -q` → Expected: `58 passed`.

---

### Task 1: Hàm thuần chia tiền `phan_bo_tien`

**Files:**
- Create: `backend/billing/phan_bo.py`
- Modify: `backend/billing/__init__.py` (export `phan_bo_tien`)
- Test: `backend/tests/test_billing.py`

**Interfaces:**
- Produces: `phan_bo_tien(so_tien: int, con_no: Sequence[tuple[str, int]]) -> tuple[list[tuple[str, int]], int]` — chia `so_tien` lần lượt theo thứ tự `con_no` (đã sắp sẵn), mỗi mục nhận tối đa số còn nợ; trả về (các phần > 0, theo thứ tự) và phần dư. `so_tien < 0` hoặc một `con_no < 0` → `BillingError`.

- [ ] **Step 1: Viết test lỗi trước**

```python
def test_phan_bo_du_tien_hai_hoa_don():
    assert phan_bo_tien(5_000_000, [("TRA", 2_000_000), ("TRB", 3_000_000)]) == ([("TRA", 2_000_000), ("TRB", 3_000_000)], 0)

def test_phan_bo_thieu_tra_cu_truoc():
    assert phan_bo_tien(2_500_000, [("TRA", 2_000_000), ("TRB", 3_000_000)]) == ([("TRA", 2_000_000), ("TRB", 500_000)], 0)

def test_phan_bo_thua():
    assert phan_bo_tien(3_100_000, [("TRA", 3_000_000)]) == ([("TRA", 3_000_000)], 100_000)

def test_phan_bo_bo_qua_hoa_don_het_no():
    assert phan_bo_tien(100_000, [("TRA", 0), ("TRB", 50_000)]) == ([("TRB", 50_000)], 50_000)

def test_phan_bo_so_am_bao_loi():
    with pytest.raises(BillingError):
        phan_bo_tien(-1, [("TRA", 10)])
    with pytest.raises(BillingError):
        phan_bo_tien(10, [("TRA", -1)])
```

- [ ] **Step 2:** `cd backend && uv run pytest tests/test_billing.py -q` → Expected: FAIL (`ImportError: phan_bo_tien`).
- [ ] **Step 3:** Viết `phan_bo_tien` trong `backend/billing/phan_bo.py`, thêm vào `__init__.py` và `__all__`.
- [ ] **Step 4:** `uv run pytest tests/test_billing.py -q` → Expected: PASS.
- [ ] **Step 5:** `git add backend/billing backend/tests/test_billing.py && git commit -m "Thêm hàm chia tiền cho nhiều hóa đơn"`

---

### Task 2: Service — khớp tự động nhiều mã, khớp tay, bỏ qua; gỡ AI khớp

**Files:**
- Modify: `backend/app/service.py` (`xu_ly_giao_dich`, thêm `khop_tay`, `bo_qua_giao_dich`; xóa `de_xuat_khop`, `_ap_khop_giao_dich` và mục `"khop_giao_dich"` trong `duyet_nhap`)
- Modify: `backend/app/payments.py` (xóa `ai_de_xuat_khop`; `nhan_tien(svc: Service, ct: str, gd: dict) -> dict` trả `{"giao_dich": gd}`)
- Modify: `backend/scripts/dev_server.py:58-64` (xóa nhánh AI giả trả `phan_bo`)
- Create: `backend/tests/test_tien_ve.py`

**Interfaces:**
- Consumes: `billing.phan_bo_tien` (Task 1).
- Produces:
  - `Service.xu_ly_giao_dich(ct: str, gd: dict) -> dict` (giữ chữ ký).
  - `Service.khop_tay(ct: str, gd_id: str, ma_hds: list[str]) -> dict` (giao dịch sau khi khớp).
  - `Service.bo_qua_giao_dich(ct: str, gd_id: str) -> dict`.
  - Giao dịch lưu thêm: `trang_thai ∈ {"chua_khop","da_khop","bo_qua"}`, `hoa_don: list[str]`, `phan_bo: list[{"ma_hd": str, "so_tien": int}]`, `khop_boi ∈ {"ma_hoa_don","chu_tro"}`, `ghi_chu: str`.

Quy tắc dùng chung (một helper riêng `_ghi_phan_bo(ct, gd, hds, khop_boi) -> dict` cho cả hai đường):
- Sắp `hds` theo `ky` tăng dần, gọi `phan_bo_tien(gd["so_tien"], [(ma_hd, tong - da_thu)])`, `ghi_thu` từng phần với `gd_id`.
- Có phần nào được ghi → `da_khop`; ghi chú `"Trả thiếu {vnd(...)}"` khi tổng nợ > số tiền, `"Trả thừa {vnd(du)}"` khi dư > 0.
- Không phần nào (mọi hóa đơn đã thu đủ) → giữ `chua_khop`, ghi chú `"Hóa đơn {mã, ...} đã thu đủ trước đó"`.

Lỗi `LoiNghiepVu` của `khop_tay`: không có giao dịch → `"Không tìm thấy giao dịch"`; trạng thái khác `chua_khop` → `"Giao dịch này đã được xử lý"`; danh sách rỗng → `"Chọn ít nhất một hóa đơn"`; mã không thuộc `ct` → `"Không tìm thấy hóa đơn {ma}"`; không ghi được đồng nào → `"Các hóa đơn đã chọn không còn nợ"`. `bo_qua_giao_dich` chỉ nhận giao dịch `chua_khop` (cùng 2 thông báo đầu).

- [ ] **Step 1: Viết test lỗi trước** trong `backend/tests/test_tien_ve.py`. Dựng dữ liệu bằng `Service(MemoryStore())` + `seed.tao_demo(svc, "ct1")` (P2 nợ kỳ trước) và lập thêm hóa đơn kỳ hiện tại cho P2 bằng cách ghi chỉ số qua `svc.de_xuat_chi_so` + `svc.duyet_nhap` rồi `svc._luu_hoa_don`. Helper `gd(noi_dung, so_tien, id=...)` tạo dict giao dịch. Các test:

```python
def test_mot_ma_khop_ngay(): ...            # trang_thai == "da_khop", hoa_don == [ma], hóa đơn "da_thu"
def test_hai_ma_tra_gop_cu_truoc(): ...     # so_tien = tổng nợ 2 kỳ → cả 2 "da_thu", phan_bo theo kỳ cũ trước
def test_hai_ma_tra_thieu(): ...            # thiếu 200_000 → kỳ cũ "da_thu", kỳ mới "thu_mot_phan", "Trả thiếu 200.000đ" in ghi_chu
def test_tra_thua(): ...                    # +100_000 → "Trả thừa 100.000đ" in ghi_chu
def test_khong_ma_de_chua_khop(): ...       # trang_thai == "chua_khop", không hóa đơn nào đổi da_thu
def test_ma_cua_nha_tro_khac_bi_bo_qua(): ...  # mã của "ct2" trong nội dung → "chua_khop" ở ct1, da_thu của ct2 không đổi
def test_hoa_don_da_thu_du(): ...           # trả lần 2 cùng mã → "chua_khop", "đã thu đủ" in ghi_chu, da_thu không đổi
def test_gui_trung_khong_ghi_hai_lan(): ...  # cùng id sau khi khop_tay → da_thu không đổi, kết quả có "trung"
def test_khop_tay(): ...                    # giao dịch không mã → khop_tay([ma]) → "da_khop", khop_boi == "chu_tro"
def test_khop_tay_hai_lan_bao_loi(): ...    # lần 2 → LoiNghiepVu "đã được xử lý"
def test_khop_tay_danh_sach_rong_va_ma_la(): ...  # [] và ["TRZZZZZZ"] → LoiNghiepVu
def test_bo_qua_roi_khop_tay_bao_loi(): ... # bo_qua → "bo_qua"; khop_tay sau đó → LoiNghiepVu
def test_nhan_tien_khong_goi_ai():
    assert "ai" not in inspect.signature(payments.nhan_tien).parameters
```

- [ ] **Step 2:** `uv run pytest tests/test_tien_ve.py -q` → Expected: FAIL (thiếu `khop_tay`, ghi chú, nhiều mã…).
- [ ] **Step 3:** Sửa `service.py` và `payments.py` theo Interfaces; xóa nhánh AI giả trong `dev_server.py`. Gọi `payments.nhan_tien` trong `handler.py` (2 chỗ) đổi thành `payments.nhan_tien(svc, ct, gd)` để không vỡ import.
- [ ] **Step 4:** `uv run pytest tests/test_tien_ve.py -q` → Expected: PASS. Chạy cả bộ: `uv run pytest -q` → chỉ được phép đỏ ở `test_anh_dong_ho_den_hoa_don_den_tien_ve` bước 6 (sửa ở Task 3).
- [ ] **Step 5:** `git add -A backend && git commit -m "Khớp tiền về bằng code: nhiều mã, khớp tay, bỏ qua; bỏ AI khớp"`

---

### Task 3: Handler — API khớp tay / bỏ qua, giả lập 4 kiểu

**Files:**
- Modify: `backend/app/handler.py` (route, `demo_tien_ve`, docstring đầu file)
- Test: `backend/tests/test_app.py` (sửa bước 5–7 của `test_anh_dong_ho_den_hoa_don_den_tien_ve`, thêm test mới)

**Interfaces:**
- Consumes: `Service.khop_tay`, `Service.bo_qua_giao_dich`, `payments.nhan_tien(svc, ct, gd)` (Task 2).
- Produces (frontend dùng ở Task 5):
  - `POST /api/giao-dich/{id}/khop` body `{"ma_hd": ["TR..."]}` → `{"giao_dich": {...}}`; route regex `(?P<id>[A-Za-z0-9-]+)`.
  - `POST /api/giao-dich/{id}/bo-qua` → `{"giao_dich": {...}}`.
  - `POST /api/demo/tien-ve` body `{"kieu": "dung_ma"|"thieu"|"gop"|"khong_ma", "phong"?: str}` → `{"giao_dich": {...}}`.

`demo_tien_ve`: chuẩn hóa `phong` bằng `chuan_hoa_ma_phong`; `gop` chọn phòng có ≥ 2 hóa đơn còn nợ, nội dung `"{ma1} {ma2} {TEN} chuyen khoan"`, số tiền = tổng nợ; không có phòng nào → `LoiNghiepVu("Chưa có phòng nào nợ từ 2 kỳ trở lên để giả lập trả gộp")`. `khong_ma`: nội dung `"{TEN} chuyen tien phong"`, số tiền = số nợ. `kieu` lạ → `LoiNghiepVu("Kiểu giả lập không hợp lệ")`.

- [ ] **Step 1: Viết test lỗi trước** trong `test_app.py`:
  - Sửa bước 6 của test luồng: `kieu="khong_ma", phong="4"` (chuỗi không có "P") → `trang_thai == "chua_khop"`, `len(bedrock.calls)` không tăng; rồi `POST /api/giao-dich/{id}/khop` với mã hóa đơn P4 → hóa đơn P4 `"da_thu"`.
  - Thêm `test_gia_lap_tra_gop(ctx)`: sau khi lập hóa đơn kỳ hiện tại cho P2 (theo mẫu bước 2–3 của test luồng), `kieu="gop", phong="P2"` → cả 2 hóa đơn P2 `"da_thu"`.
  - Thêm `test_bo_qua_giao_dich(ctx)`: `khong_ma` → `/bo-qua` → state có giao dịch `trang_thai == "bo_qua"`; gọi `/khop` sau đó → 400.
  - Thêm `test_khop_giao_dich_nha_tro_khac(ctx)`: token của nhà trọ A gọi `/khop` với id giao dịch của nhà trọ B → 400.
- [ ] **Step 2:** `uv run pytest tests/test_app.py -q` → Expected: FAIL (404 route, kiểu giả lập lạ).
- [ ] **Step 3:** Sửa `handler.py` theo Interfaces.
- [ ] **Step 4:** `uv run pytest -q` → Expected: toàn bộ PASS trừ bước 8–9 biên lai (xóa ở Task 4) — hoặc xóa luôn 2 bước đó ở đây nếu chúng chặn.
- [ ] **Step 5:** `git commit -am "API khớp tay, bỏ qua giao dịch; giả lập trả gộp và không mã"`

---

### Task 4: Bỏ biên lai ở backend

**Files:**
- Modify: `backend/app/handler.py` (xóa route + hàm `public_upload_url`, `public_bien_lai`; xóa `"bien_lai"` khỏi `state`; docstring)
- Modify: `backend/app/service.py` (xóa `ghi_bien_lai`, `bien_lais`; dòng `BL#` trong docstring sơ đồ khóa)
- Modify: `backend/app/ai.py` (`doc_anh(self, ct, image, fmt="jpeg")` — bỏ tham số `bien_lai` và nhánh `ANH_DU_PHONG if bien_lai`)
- Modify: `backend/app/agent.py:346` (`ai.doc_anh(ct, data, fmt)`)
- Modify: `backend/tests/test_app.py` (xóa bước 8–9), `backend/tests/test_deepseek.py` (xóa `test_bien_lai_khong_gui_ra_ngoai`)
- Không sửa: `app/vision.py`, `chuan_hoa_doc_anh` và `test_vision.py` (chúng xử lý ảnh mô hình tự nhận là biên lai trong chat — giữ nguyên lớp kiểm tra).

- [ ] **Step 1: Viết test lỗi trước** trong `test_app.py`:

```python
def test_khong_con_api_bien_lai(ctx):
    app, _ = ctx
    assert call(app, "POST", "/api/public/bien-lai", {"t": "x", "key": "y"})[0] == 404
    assert call(app, "POST", "/api/public/upload-url", {"t": "x"})[0] == 404
    _, s = call(app, "GET", "/api/state", token=demo(app))
    assert "bien_lai" not in s
```

- [ ] **Step 2:** `uv run pytest tests/test_app.py::test_khong_con_api_bien_lai -q` → Expected: FAIL.
- [ ] **Step 3:** Xóa mã theo danh sách Files.
- [ ] **Step 4:** `uv run pytest -q` → Expected: toàn bộ PASS. Kiểm tra không còn sót: `grep -rn "bien_lai\|bien-lai\|khop_giao_dich\|ai_de_xuat_khop" backend/app backend/scripts` → chỉ còn trong `vision.py`, `ai.py:chuan_hoa_doc_anh` và `benchmark_models.py`.
- [ ] **Step 5:** `git commit -am "Bỏ tính năng biên lai ở backend"`

---

### Task 5: Frontend

**Files:**
- Modify: `web/lib/api.ts` (xóa `BienLai`, `State.bien_lai`; `GiaoDich.trang_thai: "da_khop" | "chua_khop" | "bo_qua"`, thêm `khop_boi?: string`, `phan_bo?: { ma_hd: string; so_tien: number }[]`; giữ `taiAnh` vì chat còn dùng)
- Modify: `web/components/Tabs.tsx` (`TienVeTab`)
- Modify: `web/components/NhapPanel.tsx` (xóa mục `khop_giao_dich` và icon `Wallet` nếu thừa)
- Modify: `web/components/TrangNguoiThue.tsx` (xóa khối "Gửi ảnh biên lai", state `bl`, ref `chon`, import thừa: `LoaderCircle`, `Upload`, `taiAnh`, `thuNhoAnh`, `useRef` nếu thừa)

**Interfaces:**
- Consumes: 3 API ở Task 3.

`TienVeTab`:
- Nút giả lập: `["dung_ma","Chuyển đúng mã hóa đơn"]`, `["thieu","Chuyển thiếu tiền"]`, `["gop","Trả gộp 2 tháng"]`, `["khong_ma","Quên ghi nội dung"]`.
- Mỗi giao dịch `chua_khop`: nút "Chọn hóa đơn" mở danh sách hóa đơn còn nợ (`state.hoa_don` có `tong > da_thu`, hiện phòng · kỳ · số còn nợ, chọn được nhiều) và nút "Bỏ qua"; gọi API rồi `onXong()`; lỗi hiện dưới giao dịch.
- Badge: `da_khop` "Đã khớp" (xanh), `chua_khop` "Chưa khớp" (vàng), `bo_qua` "Không phải tiền phòng" (xám).
- Xóa `KQ_BL`, mục "Biên lai người thuê gửi" và import thừa (`ShieldCheck`, `TriangleAlert`, `Inbox` nếu không còn dùng ở chỗ khác trong file).

- [ ] **Step 1:** Sửa 4 file.
- [ ] **Step 2:** `cd web && npx tsc --noEmit && npx eslint .` → Expected: không lỗi.
- [ ] **Step 3: Thử tay ở local:** `cd backend && uv run python scripts/dev_server.py` + `cd web && npm run dev` (`.env.local`: `NEXT_PUBLIC_API_URL=http://localhost:8787`). Bấm "Dùng thử" → tab Tiền về: "Quên ghi nội dung" → giao dịch Chưa khớp → Chọn hóa đơn → Đã khớp; "Bỏ qua" → badge xám; mở link hóa đơn người thuê → không còn nút gửi biên lai. Xem ở bề rộng điện thoại (≈390px).
- [ ] **Step 4:** `git commit -am "Giao diện: khớp tay, bỏ qua giao dịch, bỏ biên lai"`

---

### Task 6: Cập nhật PROJECT.md

**Files:** Modify: `PROJECT.md`

- [ ] **Step 1:** Sửa:
  - Mục 1: bỏ câu đối soát biên lai / biên lai nghi giả.
  - Mục 5: D3, D4 → gạch, ghi "Bỏ 29/11: SePay đã xác nhận tiền thật"; D5 → "Code khớp theo mã (kể cả nhiều mã, chia từ kỳ cũ); không có mã → chủ trọ khớp tay hoặc bỏ qua. Không dùng AI"; D6 → 4 kiểu giả lập mới. Câu "Phạm vi P0" và "Ưu tiên P1" bỏ biên lai/D4.
  - Mục 6 bước 6: bỏ ý AI khớp và biên lai.
  - Mục 8: bỏ thực thể `ThanhToan` phần ảnh biên lai; `GiaoDich` cách khớp = code/chủ trọ, trạng thái thêm `bo_qua`.
  - Mục 9: xóa dòng `doi_soat_bien_lai`, `khop_giao_dich`.
  - Mục 11: dòng DeepSeek bỏ vế "biên lai của người thuê KHÔNG gửi ra ngoài".
  - Mục 12: bỏ "biên lai mẫu"/"biên lai giả" trong demo và kịch bản video 1:40–2:30.
  - Mục 14: thêm dòng `29/11/2026 | Khớp tiền về chỉ bằng code; bỏ AI khớp và bỏ biên lai | VietQR điền sẵn mã hóa đơn nên code khớp gần hết; SePay báo tiền thật nên biên lai thừa. Mất tính năng cảnh báo biên lai giả`.
  - Mục 17.1: bỏ dòng "người thuê tải biên lai" trong danh sách chưa kiểm thử.
- [ ] **Step 2:** `grep -n "biên lai\|bien_lai\|khop_giao_dich" PROJECT.md CLAUDE.md` → chỉ còn dòng nhật ký 29/11 và các dòng đã gạch. CLAUDE.md có dòng "Biên lai của người thuê chỉ đọc bằng Amazon Nova" → xóa.
- [ ] **Step 3:** `git commit -am "Cập nhật tài liệu: khớp tiền về bằng code, bỏ biên lai"`

---

### Task 7: Kiểm tra cuối và deploy

- [ ] **Step 1:** `cd backend && uv run pytest -q` → toàn bộ PASS. `cd web && npx tsc --noEmit && npx eslint .` → sạch.
- [ ] **Step 2:** Hỏi chủ dự án trước khi merge vào `main` / push (push `main` = Vercel tự deploy giao diện).
- [ ] **Step 3:** Sau khi merge: trong CloudShell `cd ~/momo-tech-2026 && git pull && bash infra/deploy_agentcore.sh` (backend đổi `handler.py`, `service.py`, `agent.py`). Thử trên link Vercel: "Dùng thử ngay" → tab Tiền về → 4 nút giả lập.

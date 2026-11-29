# Bỏ demo, thay bằng tài khoản thử nghiệm — Kế hoạch thực hiện

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bỏ đường tạo nhà trọ demo công khai; đội tạo tài khoản thử nghiệm có mật khẩu theo kịch bản dữ liệu bằng script CloudShell; giả lập tiền về chỉ cho tài khoản thử nghiệm.

**Architecture:** Đăng ký dùng chung `Service.tao_tai_khoan`. `app/seed.py` chứa các kịch bản (`trong`, `co_du_lieu`) và `tao_tai_khoan_thu` (tạo mới hoặc xóa sạch rồi điền lại tại chỗ, giữ nguyên `ct` và mật khẩu). Cờ `thu_nghiem` trong profile thay cho cờ `demo` để bật giả lập tiền về, nhãn và cảnh báo. Script `backend/scripts/tai_khoan_thu.py` là lớp CLI mỏng gọi `tao_tai_khoan_thu` trên DynamoDB.

**Tech Stack:** Python 3.12 (uv, pytest), boto3 DynamoDB; Next.js 16 + TypeScript.

**Spec:** [docs/superpowers/specs/2026-11-29-bo-demo-tai-khoan-thu-nghiem-design.md](../specs/2026-11-29-bo-demo-tai-khoan-thu-nghiem-design.md)

## Global Constraints
- Sửa PROJECT.md trước khi sửa code (Task 1).
- Mật khẩu tài khoản thử nghiệm không bao giờ nằm trong repo; script chỉ in ra màn hình.
- Không xóa nhà trọ demo cũ trên DynamoDB. Script chỉ được xóa dữ liệu của tài khoản có `thu_nghiem: true`.
- Không động vào các lớp kiểm tra đọc ảnh đồng hồ và phần tính tiền trong `billing/`.
- Script chỉ dùng thư viện chuẩn + boto3 (CloudShell có sẵn), không cần `uv`.
- Trước khi coi là xong: `cd backend && uv run pytest` xanh; `cd web && npx tsc --noEmit && npx eslint .` sạch.
- Commit sau mỗi task trên nhánh `bo-demo`; không push (người dùng tự push và mở PR).

## Review Focus
1. Chạy script với tên của một tài khoản thật (không có `thu_nghiem`) phải báo lỗi và không xóa gì — test ở Task 3.
2. Làm mới tài khoản thử nghiệm: phiên đăng nhập đang mở vẫn dùng được và thấy dữ liệu mới (vì giữ `ct`); link hóa đơn cũ trả 404 thay vì hiện hóa đơn đã bị xóa — test ở Task 3.
3. Phiên cũ của nhà trọ demo trước đây (profile `demo: true`, không có `thu_nghiem`) vẫn mở được `/api/state`, nhưng giả lập tiền về trả 403 — test ở Task 4.
4. Chạy script mà quên đặt `TABLE_NAME` phải dừng với thông báo rõ, không âm thầm ghi vào bộ nhớ — test ở Task 5.
5. Tên đăng nhập không hợp lệ hoặc đã có người dùng (kể cả khi tạo qua script) bị từ chối với cùng quy tắc như đăng ký — test ở Task 2 và Task 3.

---

### Task 1: Cập nhật PROJECT.md

**Files:**
- Modify: `PROJECT.md` (mục 7.4, 10, 12, 14, 17.1, 17.3, 17.5, dòng trạng thái đầu file)

- [ ] **Step 1: Sửa nội dung**
  - Mục 10: thay câu "Endpoint giả lập (D6) chỉ hoạt động với nhà trọ demo" bằng "chỉ hoạt động với tài khoản thử nghiệm (cờ `thu_nghiem`, chỉ đội tạo được bằng script)".
  - Mục 12: "Tài khoản demo cho giám khảo" → các tài khoản thử nghiệm `giamkhao1`… do đội tạo bằng `backend/scripts/tai_khoan_thu.py`, kịch bản `co_du_lieu` (6 phòng, 2 kỳ) hoặc `trong`; nút giả lập 4 kiểu giữ nguyên.
  - Mục 14: thêm dòng 29/11/2026: "Bỏ nút Dùng thử/nhà trọ demo công khai; đội tạo tài khoản thử nghiệm có mật khẩu bằng script theo kịch bản; giả lập tiền về chỉ cho tài khoản thử nghiệm" — lý do: demo không có mật khẩu nên thoát ra là mất đường vào; vẫn cần trải nghiệm trọn luồng cho giám khảo mà không để giao dịch giả lẫn vào dữ liệu thật.
  - Mục 17.3: thêm cách tạo/làm mới tài khoản thử nghiệm trong CloudShell:
    ```
    cd ~/momo-tech-2026/backend
    TABLE_NAME=phongtro-data python3 scripts/tai_khoan_thu.py --ten giamkhao1 --kich-ban co_du_lieu
    ```
    và ở máy local: `dev_server.py` tự tạo 2 tài khoản thử nghiệm và in mật khẩu khi khởi động. Bước 4 của 17.3 ("bấm Dùng thử ngay") đổi thành "đăng nhập bằng một tài khoản thử nghiệm".
  - Mục 17.1: bỏ dòng "Đăng ký / đăng nhập chưa từng được kiểm thử" khỏi danh sách chưa thử *chỉ khi* đã thử thật; nếu chưa thì giữ nguyên.
  - Mục 17.5: thêm "Tạo/làm mới tài khoản giám khảo lần cuối trước 23:59 ngày 03/12; sau mốc này không chạy script".
  - Mục 7.4: dòng `/app` thêm `seed (kịch bản tài khoản thử nghiệm)` thay cho `seed (nhà trọ demo)`; dòng `/scripts` thêm `tai_khoan_thu.py`.

- [ ] **Step 2: Commit**
```bash
git add PROJECT.md docs/superpowers/specs/2026-11-29-bo-demo-tai-khoan-thu-nghiem-design.md docs/superpowers/plans/2026-11-29-bo-demo-tai-khoan-thu-nghiem.md
git commit -m "Ghi quyết định bỏ demo, thay bằng tài khoản thử nghiệm"
```

---

### Task 2: `Service.tao_tai_khoan` dùng chung cho đăng ký

**Files:**
- Modify: `backend/app/service.py` (thêm 2 hàm gần `profile`/`luu_profile`)
- Modify: `backend/app/handler.py:126-144` (`dang_ky`, `dang_nhap` gọi Service)
- Test: `backend/tests/test_tai_khoan.py`

**Interfaces:**
- Produces:
  - `Service.tao_tai_khoan(ten_dn: str, mat_khau: str, ten_nha_tro: str) -> str` — chuẩn hóa `ten_dn.strip().lower()`, kiểm tra `[a-z0-9_.]{3,30}` và mật khẩu ≥ 8 ký tự (sai → `LoiNghiepVu` với đúng thông báo hiện tại), `put_if_absent("LOGIN#<ten>", "-", {"ct", "mk"})` (đã có → `LoiNghiepVu("Tên đăng nhập đã có người dùng")`), ghi profile `{"ct", "ten": ten_nha_tro[:80], "ngan_hang": None, "bang_gia": None}`. Trả `ct` (12 ký tự hex). Profile **không** còn trường `demo`.
  - `Service.tai_khoan(ten_dn: str) -> dict | None` — đọc `LOGIN#<ten đã chuẩn hóa>`, trả `{"ct", "mk"}` hoặc `None`.

- [ ] **Step 1: Viết test thất bại**
```python
def test_service_tao_tai_khoan(ctx):
    app, _ = ctx
    ct = app.svc.tao_tai_khoan(" ChuTro9 ", "matkhau123", "Nhà A")
    assert app.svc.tai_khoan("chutro9")["ct"] == ct
    assert app.svc.profile(ct)["ten"] == "Nhà A" and "demo" not in app.svc.profile(ct)
    with pytest.raises(LoiNghiepVu, match="đã có người dùng"):
        app.svc.tao_tai_khoan("chutro9", "matkhau123", "x")
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        app.svc.tao_tai_khoan("ab", "matkhau123", "x")
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        app.svc.tao_tai_khoan("chutro10", "ngan", "x")
    assert app.svc.tai_khoan("khongco") is None
```

- [ ] **Step 2: Chạy để thấy thất bại**
Run: `cd backend && uv run pytest tests/test_tai_khoan.py -v`
Expected: FAIL `AttributeError: 'Service' object has no attribute 'tao_tai_khoan'`

- [ ] **Step 3: Cài đặt hai hàm trong `service.py`; `dang_ky` gọi `tao_tai_khoan(b["ten_dang_nhap"], b["mat_khau"], b.get("ten_nha_tro") or "Nhà trọ của tôi")`, `dang_nhap` dùng `tai_khoan`.** `service.py` import `auth` (`from . import auth`) để băm mật khẩu.

- [ ] **Step 4: Chạy toàn bộ test**
Run: `cd backend && uv run pytest -q`
Expected: tất cả PASS (`test_dang_ky_dang_nhap` cũ vẫn xanh)

- [ ] **Step 5: Commit** — `git commit -am "Gom tạo tài khoản vào Service.tao_tai_khoan"`

---

### Task 3: Kịch bản và tài khoản thử nghiệm trong `seed.py`

**Files:**
- Modify: `backend/app/store.py` (thêm `keys`; `MemoryStore.delete` xóa cả bộ đếm)
- Modify: `backend/app/seed.py`
- Create: `backend/tests/test_tai_khoan_thu.py`

**Interfaces:**
- Consumes: `Service.tao_tai_khoan`, `Service.tai_khoan` (Task 2).
- Produces:
  - `Store.keys(pk: str) -> list[str]` — mọi `sk` trong partition, kể cả mục chỉ có bộ đếm (`QUOTA#…`). `DynamoStore`: query với `ProjectionExpression="sk"`, có phân trang. `MemoryStore`: hợp các `sk` trong `_d` và `_c`.
  - `KICH_BAN: dict[str, Callable[[Service, str], None]]` với khóa `"trong"` và `"co_du_lieu"`.
  - `dung_kich_ban(svc: Service, ct: str, kich_ban: str) -> None` — kịch bản lạ → `LoiNghiepVu("Kịch bản không hợp lệ: …")`. Mọi kịch bản ghi profile có `"thu_nghiem": True, "kich_ban": <tên>` và tài khoản ngân hàng giả hiện có (MB Bank, `0000000000`, `ten_tk` "NHA TRO THU NGHIEM"); **không** ghi `ACCT#`.
    - `trong`: `ten` "Nhà trọ thử nghiệm", `bang_gia` None, không phòng.
    - `co_du_lieu`: đúng dữ liệu của `tao_demo` hiện tại (6 phòng, 2 kỳ, P2 nợ, P5 thiếu 500k), `ten` "Nhà trọ Hoa Mai (thử nghiệm)". Giao dịch lịch sử đổi `"nguon": "mau"`, id tiền tố `mau-`.
  - `xoa_du_lieu_nha_tro(svc: Service, ct: str) -> None` — xóa `MAHD#<ma_hd>` và `TOKEN#<token>` của mọi hóa đơn của `ct`, rồi xóa mọi khóa trong `CT#<ct>`.
  - `tao_tai_khoan_thu(svc: Service, ten_dn: str, kich_ban: str) -> dict` — trả `{"ct": str, "ten_dang_nhap": str, "mat_khau": str | None, "lam_moi": bool}`. Kiểm tra kịch bản trước khi ghi gì. Chưa có: mật khẩu `secrets.token_urlsafe(9)`, `tao_tai_khoan`, `dung_kich_ban`, `lam_moi=False`. Đã có: profile không có `thu_nghiem` → `LoiNghiepVu("… không phải tài khoản thử nghiệm, không làm mới")` và không xóa gì; ngược lại `xoa_du_lieu_nha_tro` + `dung_kich_ban` cùng `ct`, `mat_khau=None`, `lam_moi=True`.
  - `tao_demo` vẫn còn ở task này (handler đang dùng); Task 4 xóa.

- [ ] **Step 1: Viết test thất bại** (`tests/test_tai_khoan_thu.py`, dùng fixture `ctx`, đăng nhập qua `call(app, "POST", "/api/dang-nhap", …)`)
```python
def test_tao_moi_co_du_lieu(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao1", "co_du_lieu")
    assert r["lam_moi"] is False and len(r["mat_khau"]) >= 8
    tok = dang_nhap(app, "giamkhao1", r["mat_khau"])
    _, s = call(app, "GET", "/api/state", token=tok)
    assert len(s["phong"]) == 6 and len(s["hoa_don"]) == 12
    assert s["nha_tro"]["thu_nghiem"] is True and s["nha_tro"]["kich_ban"] == "co_du_lieu"
    assert {h["phong"] for h in s["hoa_don"] if h["trang_thai"] != "da_thu"} == {"P2", "P5"}

def test_tao_moi_trong(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "thu_trong", "trong")
    p = app.svc.profile(r["ct"])
    assert p["thu_nghiem"] and p["bang_gia"] is None and app.svc.phongs(r["ct"]) == []

def test_lam_moi_giu_ct_va_phien(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao2", "co_du_lieu")
    tok = dang_nhap(app, "giamkhao2", r["mat_khau"])
    link_cu = app.svc.hoa_dons(r["ct"])[0]["token"]
    r2 = tao_tai_khoan_thu(app.svc, "giamkhao2", "trong")
    assert r2 == {"ct": r["ct"], "ten_dang_nhap": "giamkhao2", "mat_khau": None, "lam_moi": True}
    _, s = call(app, "GET", "/api/state", token=tok)       # phiên cũ vẫn dùng được
    assert s["phong"] == [] and s["hoa_don"] == [] and s["giao_dich"] == []
    assert call(app, "GET", "/api/public/hoa-don", q={"t": link_cu})[0] == 404
    assert dang_nhap(app, "giamkhao2", r["mat_khau"])     # mật khẩu giữ nguyên

def test_khong_lam_moi_tai_khoan_that(ctx):
    app, _ = ctx
    ct = app.svc.tao_tai_khoan("chutro_that", "matkhau123", "Nhà thật")
    app.svc.luu_phong(ct, {"ma": "P1", "so_nguoi": 1})
    with pytest.raises(LoiNghiepVu, match="không phải tài khoản thử nghiệm"):
        tao_tai_khoan_thu(app.svc, "chutro_that", "trong")
    assert len(app.svc.phongs(ct)) == 1

def test_kich_ban_la_khong_tao_gi(ctx):
    app, _ = ctx
    with pytest.raises(LoiNghiepVu, match="Kịch bản không hợp lệ"):
        tao_tai_khoan_thu(app.svc, "giamkhao3", "lon_xon")
    assert app.svc.tai_khoan("giamkhao3") is None

def test_ten_khong_hop_le(ctx):
    app, _ = ctx
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        tao_tai_khoan_thu(app.svc, "Giám khảo", "trong")

def test_store_keys_gom_ca_bo_dem():
    s = MemoryStore()
    s.put("CT#a", "PROFILE", {})
    s.incr("CT#a", "QUOTA#2026-11-29", {"calls": 1})
    assert sorted(s.keys("CT#a")) == ["PROFILE", "QUOTA#2026-11-29"]
    s.delete("CT#a", "QUOTA#2026-11-29")
    assert s.keys("CT#a") == ["PROFILE"]
```
`dang_nhap(app, ten, mk) -> str` là hàm nhỏ trong file test (gọi `/api/dang-nhap`, assert 200, trả token).

- [ ] **Step 2: Chạy để thấy thất bại**
Run: `cd backend && uv run pytest tests/test_tai_khoan_thu.py -v`
Expected: FAIL `ImportError: cannot import name 'tao_tai_khoan_thu'`

- [ ] **Step 3: Cài đặt `Store.keys` (Protocol + 2 lớp), sửa `MemoryStore.delete`, rồi các hàm trong `seed.py`.** `state` trong handler cần trả `thu_nghiem` và `kich_ban` để test đầu chạy: đổi tuple khóa ở `handler.py:153` thành `("ten", "demo", "thu_nghiem", "kich_ban", "ngan_hang", "bang_gia")` (Task 4 bỏ `"demo"`). Cập nhật docstring đầu `seed.py`.

- [ ] **Step 4: Chạy toàn bộ test**
Run: `cd backend && uv run pytest -q`
Expected: tất cả PASS

- [ ] **Step 5: Commit** — `git add -A backend && git commit -m "Thêm kịch bản và tài khoản thử nghiệm có làm mới"`

---

### Task 4: Bỏ đường demo trong API, chuyển test sang tài khoản thử nghiệm

**Files:**
- Modify: `backend/app/handler.py` (docstring endpoint, routes, bỏ `demo_start` và `_tao_ct`, `gia_lap_tien_ve`, `ngan_hang`, `state`, `public_hoa_don`)
- Modify: `backend/app/config.py:40` (bỏ `MAX_DEMO_ACCOUNTS`)
- Modify: `backend/app/seed.py` (bỏ `tao_demo`)
- Modify: `backend/tests/tro_giup.py`, `test_tai_khoan.py`, `test_luong_chinh.py`, `test_api_tien_ve.py`, `test_agent.py`, `test_agentcore.py`, `test_chi_so.py`, `test_gia_lap.py`, `test_tien_ve.py`, `test_anh_dong_ho.py`, `test_vision.py`

**Interfaces:**
- Consumes: `tao_tai_khoan_thu`, `dung_kich_ban` (Task 3).
- Produces:
  - API `POST /api/gia-lap/tien-ve` (thay `/api/demo/tien-ve`), cùng body; profile không có `thu_nghiem` → 403 "Chỉ tài khoản thử nghiệm mới giả lập được tiền về".
  - `POST /api/demo/start` → 404.
  - `POST /api/ngan-hang` với tài khoản thử nghiệm → 400 "Tài khoản thử nghiệm dùng tài khoản ngân hàng giả".
  - `GET /api/state` → `nha_tro` có các khóa `ten, thu_nghiem, kich_ban, ngan_hang, bang_gia` (không còn `demo`). `thu_nghiem` là `bool` (`prof.get("thu_nghiem", False)`), `kich_ban` là `str | None`.
  - `GET /api/public/hoa-don` → trường `thu_nghiem: bool` thay cho `demo`.
  - Helper test `tai_khoan_thu(app, kich_ban: str = "co_du_lieu") -> str` (token) trong `tests/tro_giup.py`, thay `demo(app)`; tên đăng nhập ngẫu nhiên `thu_<8 hex>` để gọi nhiều lần trong một test được.

- [ ] **Step 1: Sửa test trước**
  - Mọi `demo(app)` → `tai_khoan_thu(app)`; mọi `tao_demo(svc, ct)` → `dung_kich_ban(svc, ct, "co_du_lieu")`; mọi `/api/demo/tien-ve` → `/api/gia-lap/tien-ve`.
  - `test_demo_co_du_lieu` trong `test_tai_khoan.py`: xóa (Task 3 đã phủ).
  - `test_gia_lap_chi_cho_demo` → đổi tên `test_gia_lap_chi_cho_tai_khoan_thu_nghiem`, giữ assert 403 cho tài khoản đăng ký thường.
  - Thêm vào `test_tai_khoan.py`:
```python
def test_khong_con_demo_start(ctx):
    app, _ = ctx
    assert call(app, "POST", "/api/demo/start")[0] == 404

def test_phien_demo_cu_van_mo_nhung_khong_gia_lap(ctx):
    app, _ = ctx
    app.svc.luu_profile("ctcu", {"ct": "ctcu", "ten": "Nhà trọ Demo Hoa Mai", "demo": True,
                                 "ngan_hang": None, "bang_gia": None})
    tok = auth.tao_token("ctcu")
    st, s = call(app, "GET", "/api/state", token=tok)
    assert st == 200 and s["nha_tro"]["thu_nghiem"] is False and "demo" not in s["nha_tro"]
    assert call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "dung_ma"}, tok)[0] == 403

def test_tai_khoan_thu_nghiem_khong_doi_ngan_hang(ctx):
    app, _ = ctx
    st, d = call(app, "POST", "/api/ngan-hang",
                 {"bin": "970422", "so_tk": "123456", "ten_tk": "A"}, tai_khoan_thu(app))
    assert st == 400 and "ngân hàng giả" in d["loi"]
```

- [ ] **Step 2: Chạy để thấy thất bại**
Run: `cd backend && uv run pytest -q`
Expected: FAIL ở các test gọi `/api/gia-lap/tien-ve` (404) và `test_khong_con_demo_start` (200)

- [ ] **Step 3: Sửa `handler.py`, `config.py`, xóa `tao_demo` trong `seed.py`.**

- [ ] **Step 4: Chạy toàn bộ test và tìm sót**
Run: `cd backend && uv run pytest -q && grep -rn "demo" app tests scripts`
Expected: tất cả PASS; `grep` chỉ còn chuỗi trong test phiên demo cũ ở trên (không còn route, hàm hay cấu hình demo)

- [ ] **Step 5: Commit** — `git add -A backend && git commit -m "Bỏ nhà trọ demo công khai, giả lập tiền về chỉ cho tài khoản thử nghiệm"`

---

### Task 5: Script CloudShell và tài khoản thử nghiệm khi chạy local

**Files:**
- Create: `backend/scripts/tai_khoan_thu.py`
- Modify: `backend/scripts/dev_server.py` (sau khi tạo `app`)
- Test: `backend/tests/test_script_tai_khoan_thu.py`

**Interfaces:**
- Consumes: `tao_tai_khoan_thu`, `KICH_BAN` (Task 3); `DynamoStore` (`app/store.py`).
- Produces: `main(argv: list[str] | None = None, store: Store | None = None) -> int` trong `scripts/tai_khoan_thu.py`.
  - Tham số: `--ten` (bắt buộc), `--kich-ban` (bắt buộc, `choices=sorted(KICH_BAN)`).
  - `store is None` và không có biến môi trường `TABLE_NAME` → in lỗi "Chưa đặt TABLE_NAME (ví dụ TABLE_NAME=phongtro-data)" ra stderr, trả 2. Có `TABLE_NAME` → `DynamoStore(TABLE_NAME)`.
  - `LoiNghiepVu` → in thông báo ra stderr, trả 1.
  - Thành công: in tên đăng nhập, kịch bản; tạo mới thì in mật khẩu kèm dòng "Chép mật khẩu này vào hướng dẫn, không lưu vào repo"; làm mới thì in "Đã làm mới dữ liệu, mật khẩu giữ nguyên". Trả 0.
  - Đầu file: `sys.path.insert(0, <backend>)` và `sys.stdout.reconfigure(encoding="utf-8")` như `dev_server.py`; docstring ghi cách chạy trong CloudShell (lệnh ở Task 1).

- [ ] **Step 1: Viết test thất bại**
```python
def test_thieu_table_name(monkeypatch, capsys):
    monkeypatch.delenv("TABLE_NAME", raising=False)
    assert main(["--ten", "giamkhao1", "--kich-ban", "trong"]) == 2
    assert "TABLE_NAME" in capsys.readouterr().err

def test_tao_roi_lam_moi(capsys):
    store = MemoryStore()
    assert main(["--ten", "giamkhao1", "--kich-ban", "co_du_lieu"], store=store) == 0
    out = capsys.readouterr().out
    assert "giamkhao1" in out and "không lưu vào repo" in out
    assert main(["--ten", "giamkhao1", "--kich-ban", "trong"], store=store) == 0
    assert "mật khẩu giữ nguyên" in capsys.readouterr().out

def test_tai_khoan_that_bi_tu_choi(capsys):
    store = MemoryStore()
    Service(store).tao_tai_khoan("chutro_that", "matkhau123", "Nhà thật")
    assert main(["--ten", "chutro_that", "--kich-ban", "trong"], store=store) == 1
    assert "không phải tài khoản thử nghiệm" in capsys.readouterr().err
```
Test import script bằng `importlib.util.spec_from_file_location` từ `backend/scripts/tai_khoan_thu.py`.

- [ ] **Step 2: Chạy để thấy thất bại**
Run: `cd backend && uv run pytest tests/test_script_tai_khoan_thu.py -v`
Expected: FAIL (file script chưa có)

- [ ] **Step 3: Viết script.** Trong `dev_server.py`, ngay sau khi tạo `app`, gọi `tao_tai_khoan_thu(app.svc, "thu_du_lieu", "co_du_lieu")` và `tao_tai_khoan_thu(app.svc, "thu_trong", "trong")` rồi in hai cặp tên/mật khẩu; sửa docstring đầu file cho khớp.

- [ ] **Step 4: Chạy test và thử dev server**
Run: `cd backend && uv run pytest -q`
Expected: tất cả PASS
Run: `cd backend && timeout 3 uv run python scripts/dev_server.py; true`
Expected: in ra 2 tài khoản `thu_du_lieu`, `thu_trong` kèm mật khẩu trước khi server lắng nghe

- [ ] **Step 5: Commit** — `git add backend && git commit -m "Thêm script tạo tài khoản thử nghiệm cho CloudShell"`

---

### Task 6: Giao diện

**Files:**
- Modify: `web/lib/types.ts:48` (`nha_tro`: bỏ `demo`, thêm `thu_nghiem: boolean; kich_ban: string | null`)
- Modify: `web/components/BatDau.tsx`
- Modify: `web/components/Dashboard.tsx:120-124`
- Modify: `web/components/tabs/TienVeTab.tsx:17,111,122`
- Modify: `web/components/TrangNguoiThue.tsx:14,100-104`
- Modify: `web/components/ChatPanel.tsx:13-17,141-150,232-240`
- Modify: `web/app/page.tsx:126` và chữ nào trên trang chủ nhắc "Dùng thử"/"demo"

**Interfaces:**
- Consumes: API ở Task 4 (`state.nha_tro.thu_nghiem`, `state.nha_tro.kich_ban`, public `thu_nghiem`, `POST /api/gia-lap/tien-ve`).

- [ ] **Step 1: Sửa từng chỗ**
  - `BatDau.tsx`: bỏ nút "Dùng thử ngay" và dòng mô tả; form hiện sẵn ở chế độ "Đăng nhập", hai tab "Đăng nhập" / "Đăng ký" chuyển qua lại (không còn trạng thái đóng form). Nút đăng ký đổi chữ thành "Đăng ký".
  - `Dashboard.tsx`: nhãn hiện khi `state.nha_tro.thu_nghiem`, chữ "THỬ NGHIỆM · dữ liệu giả".
  - `TienVeTab.tsx`: điều kiện `state.nha_tro.thu_nghiem`; gọi `/api/gia-lap/tien-ve`; `NGUON` đổi khóa `demo` → `mau` (nhãn "dữ liệu mẫu").
  - `TrangNguoiThue.tsx`: trường `thu_nghiem`; chữ "Hóa đơn THỬ NGHIỆM với dữ liệu giả — không chuyển tiền thật."
  - `ChatPanel.tsx`: ảnh mẫu (cả khối gợi ý và hàng nút nhanh) chỉ hiện khi `state.nha_tro.kich_ban === "co_du_lieu"`; sửa comment dòng 13.
  - `page.tsx:126`: "Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả".

- [ ] **Step 2: Kiểm tra tĩnh**
Run: `cd web && npx tsc --noEmit && npx eslint . && grep -rn "demo" app components lib`
Expected: không lỗi; `grep` không còn kết quả

- [ ] **Step 3: Thử bằng dev server**
Chạy `cd backend && uv run python scripts/dev_server.py` và `cd web && npm run dev`; đăng nhập `thu_du_lieu` → thấy nhãn THỬ NGHIỆM, ảnh mẫu, nút giả lập tiền về chạy; đăng nhập `thu_trong` → không có ảnh mẫu; đăng ký tài khoản mới → không nhãn, không nút giả lập; bấm Thoát rồi đăng nhập lại `thu_du_lieu` → dữ liệu còn nguyên.

- [ ] **Step 4: Commit** — `git add web && git commit -m "Giao diện: bỏ Dùng thử, nhãn và giả lập theo tài khoản thử nghiệm"`

---

### Task 7: README và kiểm tra cuối

**Files:**
- Modify: `README.md:10,133,144-145`

- [ ] **Step 1: Sửa README**
  - Dòng 10 (mục Tài khoản): "Đăng nhập bằng tài khoản thử nghiệm ghi trong bản hướng dẫn 1 trang (đã có sẵn nhà trọ 6 phòng và nút giả lập tiền về), hoặc tự đăng ký để bắt đầu từ nhà trọ trống."
  - Dòng 133: "Tài khoản thử nghiệm dùng nút giả lập, không qua SePay."
  - Dòng 144: "Dữ liệu trong các tài khoản thử nghiệm (tên, số điện thoại, số tài khoản, chỉ số, giao dịch) là dữ liệu giả do đội tạo."

- [ ] **Step 2: Kiểm tra toàn bộ**
Run: `cd backend && uv run pytest -q && cd ../web && npx tsc --noEmit && npx eslint . && cd .. && grep -rn "Dùng thử ngay\|demo/start\|demo/tien-ve" --include=*.py --include=*.ts --include=*.tsx --include=*.md . | grep -v node_modules | grep -v docs/superpowers`
Expected: test xanh, không lỗi tĩnh, `grep` không còn kết quả (trừ nhật ký quyết định cũ trong PROJECT.md nếu có)

- [ ] **Step 3: Commit** — `git commit -am "README: tài khoản thử nghiệm thay cho Dùng thử"`

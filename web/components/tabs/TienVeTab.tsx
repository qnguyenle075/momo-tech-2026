"use client";

import { Banknote, ChevronDown, Landmark, LoaderCircle } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { tenKy, vnd } from "@/lib/format";
import type { GiaoDich, State } from "@/lib/types";
import { Badge, Button, Empty, PhongTag, cn } from "../ui";

const GIA_LAP = [
  ["dung_ma", "Chuyển đúng mã hóa đơn"],
  ["thieu", "Chuyển thiếu tiền"],
  ["gop", "Trả gộp 2 tháng"],
  ["khong_ma", "Quên ghi nội dung"],
] as const;

const NGUON = { sepay: "SePay", gia_lap: "giả lập", mau: "dữ liệu mẫu", demo: "dữ liệu mẫu" } as Record<string, string>;

function TrangThaiGD({ g }: { g: GiaoDich }) {
  if (g.trang_thai === "da_khop") return <Badge tone="green">{g.khop_boi === "chu_tro" ? "Đã khớp tay" : "Đã khớp"}</Badge>;
  if (g.trang_thai === "bo_qua") return <Badge tone="gray">Không phải tiền phòng</Badge>;
  return <Badge tone="amber">Chưa khớp</Badge>;
}

function KhopTay({ g, state, onXong }: { g: GiaoDich; state: State; onXong: () => Promise<void> }) {
  const [mo, setMo] = useState(false);
  const [chon, setChon] = useState<string[]>([]);
  const [dang, setDang] = useState(false);
  const [hoiBoQua, setHoiBoQua] = useState(false);
  const [loi, setLoi] = useState("");
  const conNo = state.hoa_don.filter((h) => h.tong > h.da_thu);

  async function goi(path: string, body: unknown) {
    setDang(true);
    setLoi("");
    try {
      await api(path, { body });
    } catch (e) {
      setLoi((e as Error).message);
      setDang(false);
      return;
    }
    // Đã khớp xong; tải lại danh sách lỗi thì chỉ báo tải lại, không báo như khớp thất bại
    await onXong().catch(() => setLoi("Đã lưu. Không tải lại được danh sách, anh/chị tải lại trang giúp em."));
  }

  return (
    <div className="mt-2">
      <div className="flex flex-wrap gap-2">
        <Button size="sm" variant="secondary" onClick={() => setMo((m) => !m)} disabled={dang}>
          Chọn hóa đơn <ChevronDown className={cn("h-4 w-4 transition", mo && "rotate-180")} />
        </Button>
        {hoiBoQua ? (
          <span className="flex flex-wrap items-center gap-1 text-sm text-stone-600">
            Không phải tiền phòng? Không hoàn tác được.
            <Button size="sm" variant="dark" onClick={() => goi(`/api/giao-dich/${g.id}/bo-qua`, {})} disabled={dang}>
              Đúng, bỏ qua
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setHoiBoQua(false)} disabled={dang}>
              Thôi
            </Button>
          </span>
        ) : (
          <Button size="sm" variant="ghost" onClick={() => setHoiBoQua(true)} disabled={dang}>
            Bỏ qua
          </Button>
        )}
      </div>
      {mo && (
        <div className="mt-2 rounded-xl bg-stone-50 p-2 ring-1 ring-stone-200">
          {conNo.length === 0 ? (
            <p className="p-1 text-sm text-stone-500">Không còn hóa đơn nào đang nợ.</p>
          ) : (
            <ul className="space-y-1">
              {conNo.map((h) => (
                <li key={h.ma_hd}>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-sm hover:bg-white">
                    <input
                      type="checkbox"
                      className="h-4 w-4 accent-teal-700"
                      checked={chon.includes(h.ma_hd)}
                      onChange={(e) => setChon((c) => (e.target.checked ? [...c, h.ma_hd] : c.filter((x) => x !== h.ma_hd)))}
                    />
                    <PhongTag ma={h.phong} />
                    <span className="min-w-0 flex-1 truncate text-stone-600">{tenKy(h.ky)}</span>
                    <span className="tabular-nums">{vnd(h.tong - h.da_thu)}</span>
                  </label>
                </li>
              ))}
            </ul>
          )}
          <Button size="sm" className="mt-2 w-full" disabled={dang || chon.length === 0} onClick={() => goi(`/api/giao-dich/${g.id}/khop`, { ma_hd: chon })}>
            {dang && <LoaderCircle className="h-4 w-4 animate-spin" />}
            Khớp với {chon.length || ""} hóa đơn đã chọn
          </Button>
        </div>
      )}
      {loi && <p className="mt-1 text-sm text-red-600">{loi}</p>}
    </div>
  );
}

function TaiKhoanNhanTien({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const nh = state.nha_tro.ngan_hang;
  const [mo, setMo] = useState(!nh);
  const [bin, setBin] = useState(nh?.bin || state.ds_ngan_hang[0]?.bin || "");
  const [soTk, setSoTk] = useState(nh?.so_tk || "");
  const [tenTk, setTenTk] = useState(nh?.ten_tk || "");
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");
  const input = "w-full rounded-lg border-0 bg-white px-3 py-2 text-sm ring-1 ring-inset ring-stone-300 focus:ring-2 focus:ring-teal-600 outline-none";

  async function luu(e: React.FormEvent) {
    e.preventDefault();
    setDang(true);
    setLoi("");
    try {
      const ten = state.ds_ngan_hang.find((x) => x.bin === bin)?.ten || "";
      await api("/api/ngan-hang", { body: { bin, ten_ngan_hang: ten, so_tk: soTk, ten_tk: tenTk } });
      await onXong();
      setMo(false);
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <div className={cn("rounded-xl p-3 ring-1", nh ? "bg-white ring-stone-200" : "bg-amber-50 ring-amber-200")}>
      <div className="flex items-start gap-2.5">
        <Landmark className={cn("mt-0.5 h-4.5 w-4.5 shrink-0", nh ? "text-stone-500" : "text-amber-700")} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium">Tài khoản nhận tiền</p>
          {nh ? (
            <p className="text-sm text-stone-600">
              {nh.ten_ngan_hang} · <span className="tabular-nums">{nh.so_tk}</span> · {nh.ten_tk}
            </p>
          ) : (
            <p className="text-sm text-amber-800">Chưa cài — hóa đơn chưa có mã VietQR để người thuê quét.</p>
          )}
        </div>
        {nh && !state.nha_tro.thu_nghiem && !mo && (
          <Button size="sm" variant="secondary" onClick={() => setMo(true)}>
            Đổi
          </Button>
        )}
      </div>
      {state.nha_tro.thu_nghiem ? (
        <p className="mt-1.5 text-xs text-stone-500">Tài khoản thử nghiệm dùng tài khoản ngân hàng giả, không đổi được.</p>
      ) : (
        mo && (
          <form onSubmit={luu} className="mt-3 space-y-2">
            <select className={input} value={bin} onChange={(e) => setBin(e.target.value)}>
              {state.ds_ngan_hang.map((x) => (
                <option key={x.bin} value={x.bin}>
                  {x.ten}
                </option>
              ))}
            </select>
            <input className={input} placeholder="Số tài khoản" inputMode="numeric" value={soTk} onChange={(e) => setSoTk(e.target.value)} />
            <input className={input} placeholder="Tên chủ tài khoản" value={tenTk} onChange={(e) => setTenTk(e.target.value)} />
            <p className="text-xs text-stone-500">
              Số tài khoản dùng để tạo mã VietQR. Khi bật SePay, giao dịch tiền vào tài khoản này (số tiền, nội dung) đi qua SePay để tự khớp hóa đơn.
            </p>
            <div className="flex gap-2">
              <Button size="sm" variant="dark" disabled={dang || !soTk || !tenTk}>
                {dang && <LoaderCircle className="h-4 w-4 animate-spin" />}
                Lưu
              </Button>
              {nh && (
                <Button size="sm" variant="secondary" type="button" onClick={() => setMo(false)}>
                  Hủy
                </Button>
              )}
            </div>
            {loi && <p className="text-sm text-red-600">{loi}</p>}
          </form>
        )
      )}
    </div>
  );
}

export function TienVeTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const [dang, setDang] = useState("");
  const [loi, setLoi] = useState("");

  async function giaLap(kieu: string) {
    setDang(kieu);
    setLoi("");
    try {
      await api("/api/gia-lap/tien-ve", { body: { kieu } });
      await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang("");
    }
  }

  return (
    <div className="space-y-4">
      <TaiKhoanNhanTien state={state} onXong={onXong} />
      {state.nha_tro.thu_nghiem && (
        <div className="rounded-xl bg-sky-50 p-3 ring-1 ring-sky-200">
          <p className="text-sm font-medium text-sky-900">Giả lập tiền vào tài khoản</p>
          <p className="text-xs text-sky-800/80">
            Bản thật nhận tiền tự động qua SePay. Hệ thống tự khớp theo mã hóa đơn trong nội dung chuyển khoản.
          </p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {GIA_LAP.map(([k, ten]) => (
              <Button key={k} size="sm" variant="secondary" onClick={() => giaLap(k)} disabled={!!dang}>
                {dang === k && <LoaderCircle className="h-4 w-4 animate-spin" />}
                {ten}
              </Button>
            ))}
          </div>
          {loi && <p className="mt-2 text-sm text-red-600">{loi}</p>}
        </div>
      )}

      <section>
        <h3 className="mb-1 text-sm font-semibold text-stone-500">Giao dịch</h3>
        {state.giao_dich.length === 0 ? (
          <Empty icon={<Banknote className="h-6 w-6" />} title="Chưa có tiền về" />
        ) : (
          <ul className="divide-y divide-stone-100">
            {state.giao_dich.map((g) => (
              <li key={g.id} className="flex items-start gap-3 py-2.5">
                <span
                  className={cn(
                    "mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl",
                    g.trang_thai === "da_khop" ? "bg-emerald-50 text-emerald-700" : g.trang_thai === "bo_qua" ? "bg-stone-100 text-stone-500" : "bg-amber-50 text-amber-700",
                  )}
                >
                  <Banknote className="h-4.5 w-4.5" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold tabular-nums text-emerald-700">+{vnd(g.so_tien)}</p>
                    <TrangThaiGD g={g} />
                  </div>
                  <p className="truncate text-sm text-stone-600">“{g.noi_dung}”</p>
                  <p className="text-xs text-stone-400">
                    {g.thoi_gian} · {NGUON[g.nguon] || g.nguon}
                    {g.ghi_chu && <span className="text-amber-700"> · {g.ghi_chu}</span>}
                  </p>
                  {g.trang_thai === "chua_khop" && <KhopTay g={g} state={state} onXong={onXong} />}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

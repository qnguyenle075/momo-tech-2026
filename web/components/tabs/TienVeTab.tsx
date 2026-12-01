"use client";

import { Banknote, ChevronDown, Landmark, LoaderCircle } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { ngayGio, tenKy, vnd } from "@/lib/format";
import type { GiaoDich, State } from "@/lib/types";
import { Badge, Button, Empty, PhongTag, cn } from "../ui";

const GIA_LAP = [
  ["dung_ma", "Chuyển đúng mã hóa đơn"],
  ["thieu", "Chuyển thiếu tiền"],
  ["gop", "Trả gộp 2 tháng"],
  ["khong_ma", "Quên ghi nội dung"],
] as const;

const NGUON = { sepay: "SePay", gia_lap: "Giả lập", mau: "Dữ liệu mẫu", demo: "Dữ liệu mẫu", tay: "Ghi tay" } as Record<string, string>;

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
          <span className="flex flex-wrap items-center gap-1 text-sm text-muc-2">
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
        <div className="mt-2 rounded-xl bg-mat p-2 ring-1 ring-vach">
          {conNo.length === 0 ? (
            <p className="p-1 text-sm text-muc-3">Không còn hóa đơn nào đang nợ.</p>
          ) : (
            <ul className="space-y-1">
              {conNo.map((h) => (
                <li key={h.ma_hd}>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-sm hover:bg-giay">
                    <input
                      type="checkbox"
                      className="h-4 w-4 accent-bien-700"
                      checked={chon.includes(h.ma_hd)}
                      onChange={(e) => setChon((c) => (e.target.checked ? [...c, h.ma_hd] : c.filter((x) => x !== h.ma_hd)))}
                    />
                    <PhongTag ma={h.phong} />
                    <span className="min-w-0 flex-1 truncate text-muc-2">{tenKy(h.ky)}</span>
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
      {loi && <p className="mt-1 text-sm text-dau">{loi}</p>}
    </div>
  );
}

export function TaiKhoanNhanTien({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const nh = state.nha_tro.ngan_hang;
  const [mo, setMo] = useState(!nh);
  const [bin, setBin] = useState(nh?.bin || state.ds_ngan_hang[0]?.bin || "");
  const [soTk, setSoTk] = useState(nh?.so_tk || "");
  const [tenTk, setTenTk] = useState(nh?.ten_tk || "");
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");
  const input = "w-full rounded-lg border-0 bg-giay px-3 py-2 text-sm ring-1 ring-inset ring-vach-dam focus:ring-2 focus:ring-bien-600 outline-none";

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
    <div className={cn(!nh && "rounded-xl bg-vang-nen p-3 ring-1 ring-vang-vien")}>
      <div className="flex items-start gap-2.5">
        <Landmark className={cn("mt-0.5 h-4.5 w-4.5 shrink-0", nh ? "text-muc-3" : "text-vang")} />
        <div className="min-w-0 flex-1">
          <p className="text-base font-semibold">Tài khoản nhận tiền</p>
          {nh ? (
            <p className="text-sm text-muc-2">
              {nh.ten_ngan_hang}, số tài khoản <span className="tabular-nums">{nh.so_tk}</span>
              <br />
              {nh.ten_tk}
            </p>
          ) : (
            <p className="text-sm text-vang">Chưa cài. Hóa đơn chưa có mã VietQR để người thuê quét.</p>
          )}
        </div>
        {nh && !state.nha_tro.thu_nghiem && !mo && (
          <Button size="sm" variant="secondary" onClick={() => setMo(true)}>
            Đổi
          </Button>
        )}
      </div>
      {state.nha_tro.thu_nghiem ? (
        <p className="mt-1.5 text-xs text-muc-3">Tài khoản thử nghiệm dùng tài khoản ngân hàng giả, không đổi được.</p>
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
            <p className="text-xs text-muc-3">
              Số tài khoản dùng để tạo mã VietQR. Khi bật SePay, giao dịch tiền vào tài khoản này (số tiền, nội dung) đi qua SePay để tự khớp hóa đơn.
            </p>
            <div className="flex gap-2">
              <Button type="submit" size="sm" variant="dark" disabled={dang || !soTk || !tenTk}>
                {dang && <LoaderCircle className="h-4 w-4 animate-spin" />}
                Lưu
              </Button>
              {nh && (
                <Button size="sm" variant="secondary" type="button" onClick={() => setMo(false)}>
                  Hủy
                </Button>
              )}
            </div>
            {loi && <p className="text-sm text-dau">{loi}</p>}
          </form>
        )
      )}
    </div>
  );
}

export function TienVeTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const [dang, setDang] = useState("");
  const [loi, setLoi] = useState("");
  const tong = state.giao_dich.reduce((s, g) => s + g.so_tien, 0);
  const chuaKhop = state.giao_dich.filter((g) => g.trang_thai === "chua_khop").length;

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
    // Hai cột: sổ giao dịch bên trái; tổng kết và giả lập bên phải (lên đầu trên màn hẹp)
    <div className="grid flex-1 grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
      <aside className="flex flex-col gap-6 xl:sticky xl:top-10 xl:order-2">
        <section className="giay-cotton-phang px-6 py-6">
          <h2 className="font-bien text-[1.75rem]">Tổng tiền về</h2>
          <p className="mt-4 font-bien text-[2.25rem] leading-none tabular-nums">{vnd(tong)}</p>
          <p className="mt-2 text-[15px] text-muc-2">{state.giao_dich.length} giao dịch</p>
          <p className="mt-4 border-t border-vach pt-4 text-[15px]">
            {chuaKhop > 0 ? (
              <span className="font-semibold">{chuaKhop} khoản chưa biết của phòng nào, cần khớp tay</span>
            ) : (
              <span className="text-muc-2">Mọi khoản đã khớp với hóa đơn</span>
            )}
          </p>
        </section>
        {state.nha_tro.thu_nghiem && (
          <section className="giay-cotton-phang px-6 py-6">
            <h2 className="font-bien text-[1.75rem]">Giả lập tiền vào</h2>
            <p className="mt-2 text-[15px] text-muc-2">
              Bản thật nhận tiền tự động qua SePay và tự khớp theo mã hóa đơn trong nội dung chuyển khoản.
            </p>
            <div className="mt-4 grid gap-2">
              {GIA_LAP.map(([k, ten]) => (
                <Button key={k} variant="secondary" className="w-full !justify-start" onClick={() => giaLap(k)} disabled={!!dang}>
                  {dang === k && <LoaderCircle className="h-4 w-4 animate-spin" />}
                  {ten}
                </Button>
              ))}
            </div>
            {loi && <p className="mt-2 text-sm text-dau">{loi}</p>}
          </section>
        )}
      </aside>

      <section className="giay-cotton-phang min-w-0 px-4 pb-3 pt-6 sm:px-7">
        <h2 className="mb-4 font-bien text-[1.75rem]">Giao dịch</h2>
        {state.giao_dich.length === 0 ? (
          <Empty icon={<Banknote className="h-6 w-6" />} title="Chưa có tiền về" />
        ) : (
          <ul className="divide-y divide-vach border-y border-t-muc border-b-vach">
            {state.giao_dich.map((g) => (
              <li key={g.id} className="flex items-start gap-3 px-1 py-4">
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-bien text-xl leading-tight tabular-nums">+{vnd(g.so_tien)}</p>
                    <TrangThaiGD g={g} />
                  </div>
                  <p className="mt-1 truncate text-[15px] text-muc-2">“{g.noi_dung}”</p>
                  <p className="mt-0.5 text-sm text-muc-3">
                    {ngayGio(g.thoi_gian)}, {(NGUON[g.nguon] || g.nguon).toLowerCase()}
                    {g.ghi_chu && <span className="block text-vang">{g.ghi_chu}</span>}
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

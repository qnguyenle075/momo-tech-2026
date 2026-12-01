"use client";

// Sổ thu: MỌI khoản tiền đã nhận (chỉ thêm, không mất khi trả phòng xóa hóa đơn). Lọc theo ngày; con số, biểu đồ cột
// theo tháng (khoảng ngắn thì theo ngày), theo phòng, theo cách trả, và bảng từng khoản.
// Biểu đồ một chuỗi số liệu → một màu mực, không cần chú giải; số tiền in bằng màu chữ, rê / chạm vào cột để xem số.

import { LoaderCircle, NotebookTabs } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Empty, Stat, TieuDe, cn } from "@/components/ui";
import { api } from "@/lib/api";
import { ngayGio, vnd } from "@/lib/format";

type KhoanThu = {
  luc: string;
  so_tien: number;
  nguon: "tien_mat" | "bien_lai" | "tro_ly" | "chuyen_khoan" | "huy";
  phong: string;
  ten_nguoi_thue: string | null;
  ma_hd: string;
  ky: string;
  khoan: string;
};

const TEN_NGUON: Record<KhoanThu["nguon"], string> = {
  tien_mat: "Tiền mặt (ghi tay)",
  bien_lai: "Duyệt biên lai",
  tro_ly: "Trợ lý ghi thu",
  chuyen_khoan: "Chuyển khoản tự khớp",
  huy: "Hủy ghi thu",
};

const ngay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const dauThang = (d: Date, luiThang = 0) => new Date(d.getFullYear(), d.getMonth() - luiThang, 1);

const MOC = [
  ["thang", "Tháng này"],
  ["3t", "3 tháng"],
  ["6t", "6 tháng"],
  ["nam", "Năm nay"],
  ["het", "Tất cả"],
] as const;
type Moc = (typeof MOC)[number][0];

function khoangCua(m: Moc): { tu: string; den: string } {
  const hom = new Date();
  const den = ngay(hom);
  if (m === "thang") return { tu: ngay(dauThang(hom)), den };
  if (m === "3t") return { tu: ngay(dauThang(hom, 2)), den };
  if (m === "6t") return { tu: ngay(dauThang(hom, 5)), den };
  if (m === "nam") return { tu: `${hom.getFullYear()}-01-01`, den };
  return { tu: "", den: "" };
}

/** 3.500.000 → "3,5 tr"; 250.000 → "250k" (nhãn trục). */
function gon(n: number): string {
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tr`;
  if (Math.abs(n) >= 1_000) return `${Math.round(n / 1_000)}k`;
  return String(n);
}

/** Mức trên cùng của trục: số tròn gần nhất ≥ giá trị lớn nhất. */
function mucTron(max: number): number {
  if (max <= 0) return 1;
  const b = 10 ** Math.floor(Math.log10(max));
  return [1, 2, 2.5, 5, 10].map((x) => x * b).find((x) => x >= max)!;
}

type Cot = { nhan: string; nhanDai: string; tong: number };

function cacCot(thu: KhoanThu[], tu: string, den: string): Cot[] {
  if (!thu.length) return [];
  const a = tu || thu[thu.length - 1].luc.slice(0, 10);
  const b = den || thu[0].luc.slice(0, 10);
  const soNgay = (new Date(b).getTime() - new Date(a).getTime()) / 86_400_000;
  const theoNgay = soNgay <= 62;
  const tong = new Map<string, number>();
  for (const x of thu) {
    const k = theoNgay ? x.luc.slice(0, 10) : x.luc.slice(0, 7);
    tong.set(k, (tong.get(k) ?? 0) + x.so_tien);
  }
  // đủ mọi tháng / ngày trong khoảng (kể cả không thu đồng nào), để trục thời gian không bị nhảy cóc
  const ra: Cot[] = [];
  const d = new Date(`${a}T00:00:00`);
  const cuoi = new Date(`${b}T00:00:00`);
  if (!theoNgay) d.setDate(1);
  while (d <= cuoi && ra.length < 400) {
    const k = theoNgay ? ngay(d) : ngay(d).slice(0, 7);
    ra.push({
      nhan: theoNgay ? String(d.getDate()) : `T${d.getMonth() + 1}`,
      nhanDai: theoNgay ? `${d.getDate()}/${d.getMonth() + 1}/${d.getFullYear()}` : `Tháng ${d.getMonth() + 1}/${d.getFullYear()}`,
      tong: tong.get(k) ?? 0,
    });
    if (theoNgay) d.setDate(d.getDate() + 1);
    else d.setMonth(d.getMonth() + 1);
  }
  return ra;
}

/** Biểu đồ cột một chuỗi: cột mực bo 4px ở đầu, cách nhau 2px; vùng bấm cao hết khung; số tiền hiện khi rê / chạm. */
function BieuDoCot({ cot }: { cot: Cot[] }) {
  const [chon, setChon] = useState<number | null>(null);
  const tran = mucTron(Math.max(0, ...cot.map((c) => c.tong)));
  const nhanCach = Math.max(1, Math.ceil(cot.length / 12)); // nhãn trục x thưa ra khi nhiều cột
  return (
    <div>
      {/* chừa chỗ phía trên cho khung số tiền của cột cao nhất */}
      <div className="relative mt-16 h-64">
        {/* lưới ngang mờ, nhãn trục y ở trái */}
        {[1, 0.5, 0].map((t) => (
          <div key={t} className="absolute inset-x-0 flex items-center gap-2" style={{ top: `${(1 - t) * 100}%` }}>
            <span className="w-12 -translate-y-1/2 text-right text-xs tabular-nums text-muc-3">{gon(tran * t)}</span>
            <span className={cn("h-px flex-1 -translate-y-1/2", t === 0 ? "bg-vach-dam" : "bg-vach")} />
          </div>
        ))}
        <div className="absolute inset-y-0 left-14 right-0 flex items-end gap-[2px]">
          {cot.map((c, i) => (
            <button
              key={c.nhanDai}
              type="button"
              aria-label={`${c.nhanDai}: ${vnd(c.tong)}`}
              onMouseEnter={() => setChon(i)}
              onMouseLeave={() => setChon(null)}
              onFocus={() => setChon(i)}
              onBlur={() => setChon(null)}
              onClick={() => setChon(i)}
              className="relative flex h-full min-w-0 flex-1 items-end"
            >
              <span
                className={cn(
                  "block w-full rounded-t-[4px] bg-muc transition-opacity duration-[120ms]",
                  chon !== null && chon !== i && "opacity-40",
                )}
                style={{ height: `${(Math.max(0, c.tong) / tran) * 100}%`, minHeight: c.tong > 0 ? 2 : 0 }}
              />
              {chon === i && (
                <span
                  className={cn(
                    "giay-cotton pointer-events-none absolute z-10 whitespace-nowrap px-3 py-2 text-left text-sm",
                    i > cot.length / 2 ? "right-0" : "left-0",
                  )}
                  style={{ bottom: `calc(${(Math.max(0, c.tong) / tran) * 100}% + 8px)` }}
                >
                  <span className="block text-muc-3">{c.nhanDai}</span>
                  <span className="block font-semibold tabular-nums">{vnd(c.tong)}</span>
                </span>
              )}
            </button>
          ))}
        </div>
      </div>
      <div className="ml-14 mt-2 flex gap-[2px]">
        {cot.map((c, i) => (
          <span key={c.nhanDai} className="min-w-0 flex-1 truncate text-center text-xs text-muc-3">
            {i % nhanCach === 0 ? c.nhan : ""}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function SoThu() {
  const [moc, setMoc] = useState<Moc | null>("6t");
  const [khoang, setKhoang] = useState(() => khoangCua("6t"));
  const [thu, setThu] = useState<KhoanThu[] | null>(null);
  const [loi, setLoi] = useState("");
  const [soDong, setSoDong] = useState(50);

  useEffect(() => {
    let huy = false;
    const q = new URLSearchParams();
    if (khoang.tu) q.set("tu", khoang.tu);
    if (khoang.den) q.set("den", khoang.den);
    api<{ thu: KhoanThu[] }>(`/api/so-thu?${q}`)
      .then((r) => {
        if (huy) return;
        setThu(r.thu);
        setLoi("");
        setSoDong(50);
      })
      .catch((e) => !huy && setLoi((e as Error).message));
    return () => {
      huy = true;
    };
  }, [khoang]);

  const so = useMemo(() => {
    const ds = thu ?? [];
    const nhan = ds.filter((x) => x.so_tien > 0);
    const huy = ds.filter((x) => x.so_tien < 0);
    const tong = ds.reduce((t, x) => t + x.so_tien, 0);
    const cot = cacCot(ds, khoang.tu, khoang.den);
    const thangs = new Set(ds.map((x) => x.luc.slice(0, 7)));
    const theoPhong = new Map<string, { tong: number; ten: string | null }>();
    for (const x of ds) {
      const p = theoPhong.get(x.phong) ?? { tong: 0, ten: x.ten_nguoi_thue };
      p.tong += x.so_tien;
      theoPhong.set(x.phong, p);
    }
    const phongs = [...theoPhong.entries()].sort((a, b) => b[1].tong - a[1].tong);
    const theoNguon = new Map<KhoanThu["nguon"], { tong: number; n: number }>();
    for (const x of ds) {
      const v = theoNguon.get(x.nguon) ?? { tong: 0, n: 0 };
      v.tong += x.so_tien;
      v.n += 1;
      theoNguon.set(x.nguon, v);
    }
    return {
      tong,
      soKhoan: nhan.length,
      tbThang: thangs.size ? Math.round(tong / thangs.size) : 0,
      soThang: thangs.size,
      daHuy: Math.abs(huy.reduce((t, x) => t + x.so_tien, 0)),
      soHuy: huy.length,
      cot,
      phongs,
      maxPhong: Math.max(1, ...phongs.map(([, v]) => v.tong)),
      nguon: [...theoNguon.entries()].sort((a, b) => b[1].tong - a[1].tong),
    };
  }, [thu, khoang]);

  const chonMoc = (m: Moc) => {
    setMoc(m);
    setKhoang(khoangCua(m));
  };
  const o = "min-h-10 rounded-[8px] border border-vach-dam bg-cotton px-3 text-[15px] text-in";

  return (
    <div className="flex flex-1 flex-col">
      <TieuDe ten="Sổ thu" mo_ta="Mọi khoản tiền đã nhận. Trả phòng xóa hóa đơn nhưng không xóa sổ này." />

      {/* Bộ lọc: một hàng phía trên mọi biểu đồ */}
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <div className="ranh inline-flex max-w-full gap-1 overflow-x-auto p-1">
          {MOC.map(([m, ten]) => (
            <button
              key={m}
              type="button"
              onClick={() => chonMoc(m)}
              className={cn("whitespace-nowrap rounded-[8px] px-4 py-2 text-[15px] font-medium", moc === m ? "nut-cotton text-in" : "text-muc-2 transition-colors duration-[120ms] hover:text-muc")}
            >
              {ten}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-[15px] text-muc-2">
          Từ
          <input type="date" className={o} value={khoang.tu} max={khoang.den || undefined} onChange={(e) => { setMoc(null); setKhoang((k) => ({ ...k, tu: e.target.value })); }} />
        </label>
        <label className="flex items-center gap-2 text-[15px] text-muc-2">
          đến
          <input type="date" className={o} value={khoang.den} min={khoang.tu || undefined} onChange={(e) => { setMoc(null); setKhoang((k) => ({ ...k, den: e.target.value })); }} />
        </label>
      </div>

      {loi && <p className="mb-4 text-dau">{loi}</p>}
      {thu === null ? (
        <div className="grid flex-1 place-items-center text-muc-3">
          <LoaderCircle className="h-6 w-6 animate-spin" />
        </div>
      ) : thu.length === 0 ? (
        <div className="giay-cotton-phang grid flex-1 place-items-center">
          <Empty icon={<NotebookTabs className="h-10 w-10" />} title="Chưa có khoản thu nào trong khoảng này">
            Chọn khoảng ngày khác, hoặc “Tất cả”.
          </Empty>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            <div className="giay-cotton-phang px-5 py-5">
              <Stat label="Đã nhận" value={vnd(so.tong)} hint="Sau khi trừ các lần hủy" />
            </div>
            <div className="giay-cotton-phang px-5 py-5">
              <Stat label="Số khoản" value={String(so.soKhoan)} hint="Mỗi lần ghi thu là một khoản" />
            </div>
            <div className="giay-cotton-phang px-5 py-5">
              <Stat label="Trung bình mỗi tháng" value={vnd(so.tbThang)} hint={`Trên ${so.soThang} tháng có thu`} />
            </div>
            <div className="giay-cotton-phang px-5 py-5">
              <Stat label="Đã hủy" value={vnd(so.daHuy)} hint={so.soHuy ? `${so.soHuy} lần ghi nhầm` : "Không có"} />
            </div>
          </div>

          <div className="mt-6 grid grid-cols-1 items-start gap-6 2xl:grid-cols-[minmax(0,1fr)_23rem]">
            <section className="giay-cotton-phang min-w-0 px-5 pb-5 pt-6 sm:px-7">
              <h2 className="mb-5 font-bien text-[1.75rem]">Tiền nhận theo {so.cot.length && so.cot[0].nhan.startsWith("T") ? "tháng" : "ngày"}</h2>
              <BieuDoCot cot={so.cot} />
            </section>

            <div className="grid min-w-0 gap-6 md:grid-cols-2 2xl:grid-cols-1">
              <section className="giay-cotton-phang px-6 py-6">
                <h2 className="mb-4 font-bien text-[1.75rem]">Theo phòng</h2>
                <ul className="grid gap-3">
                  {so.phongs.map(([ma, v]) => (
                    <li key={ma}>
                      <div className="flex items-baseline justify-between gap-3 text-[15px]">
                        <span className="min-w-0 truncate">
                          <b>{ma}</b> <span className="text-muc-2">{v.ten}</span>
                        </span>
                        <span className="shrink-0 tabular-nums">{vnd(v.tong)}</span>
                      </div>
                      <div className="ranh mt-1 h-2 overflow-hidden rounded-full p-0" aria-hidden="true">
                        <div className="h-full origin-left rounded-full bg-muc" style={{ transform: `scaleX(${Math.max(0, v.tong) / so.maxPhong})` }} />
                      </div>
                    </li>
                  ))}
                </ul>
              </section>
              <section className="giay-cotton-phang px-6 py-6">
                <h2 className="mb-3 font-bien text-[1.75rem]">Theo cách trả</h2>
                <dl className="text-[15px]">
                  {so.nguon.map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-3 border-b border-vach py-2.5 last:border-b-0">
                      <dt className="text-muc-2">
                        {TEN_NGUON[k]} <span className="text-muc-3">({v.n})</span>
                      </dt>
                      <dd className="tabular-nums">{vnd(v.tong)}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            </div>
          </div>

          <section className="giay-cotton-phang mt-6 min-w-0 px-4 pb-3 pt-6 sm:px-7">
            <h2 className="mb-4 font-bien text-[1.75rem]">Từng khoản ({thu.length})</h2>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[40rem] text-[15px]">
                <thead>
                  <tr className="border-b border-muc text-left text-sm text-muc-3">
                    <th className="py-2 pr-4 font-normal">Lúc nhận</th>
                    <th className="py-2 pr-4 font-normal">Phòng</th>
                    <th className="py-2 pr-4 font-normal">Khoản</th>
                    <th className="py-2 pr-4 font-normal">Cách trả</th>
                    <th className="py-2 text-right font-normal">Số tiền</th>
                  </tr>
                </thead>
                <tbody>
                  {thu.slice(0, soDong).map((x) => (
                    <tr key={x.luc + x.ma_hd + x.so_tien} className="border-b border-vach">
                      <td className="whitespace-nowrap py-2.5 pr-4 text-muc-2">{ngayGio(x.luc)}</td>
                      <td className="py-2.5 pr-4">
                        <b>{x.phong}</b> <span className="text-muc-2">{x.ten_nguoi_thue}</span>
                      </td>
                      <td className="py-2.5 pr-4">{x.khoan}</td>
                      <td className="py-2.5 pr-4 text-muc-2">{TEN_NGUON[x.nguon]}</td>
                      <td className={cn("whitespace-nowrap py-2.5 text-right tabular-nums", x.so_tien < 0 ? "text-muc-2" : "font-semibold")}>
                        {x.so_tien < 0 ? `−${vnd(-x.so_tien)}` : vnd(x.so_tien)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {thu.length > soDong && (
              <button type="button" onClick={() => setSoDong((n) => n + 100)} className="mt-3 text-[15px] font-medium underline underline-offset-4">
                Xem thêm {Math.min(100, thu.length - soDong)} khoản
              </button>
            )}
          </section>
        </>
      )}
    </div>
  );
}

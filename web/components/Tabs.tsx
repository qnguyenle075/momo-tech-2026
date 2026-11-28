"use client";

import { Banknote, Check, ChevronDown, Copy, ExternalLink, Inbox, LoaderCircle, Receipt, ShieldCheck, TriangleAlert, Users, Zap } from "lucide-react";
import { useMemo, useState } from "react";
import { api, tenKy, vnd, type State } from "@/lib/api";
import { Badge, Button, Empty, PhongTag, cn } from "./ui";

const TRANG_THAI = {
  da_thu: { ten: "Đã thu", tone: "green" },
  thu_mot_phan: { ten: "Thu một phần", tone: "amber" },
  chua_thu: { ten: "Chưa thu", tone: "gray" },
} as const;

// ---------------- Hóa đơn ----------------

export function HoaDonTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const kys = useMemo(() => [...new Set(state.hoa_don.map((h) => h.ky))].sort().reverse(), [state.hoa_don]);
  const [chon, setChon] = useState<string | null>(null);
  const ky = chon && kys.includes(chon) ? chon : kys[0];
  const [mo, setMo] = useState<string | null>(null);
  const [daChep, setDaChep] = useState("");

  if (kys.length === 0)
    return (
      <Empty icon={<Receipt className="h-6 w-6" />} title="Chưa có hóa đơn">
        Chốt chỉ số điện các phòng, rồi nhắn trợ lý <b>“lập hóa đơn tháng này”</b>.
      </Empty>
    );

  const ds = state.hoa_don.filter((h) => h.ky === ky).sort((a, b) => Number(a.phong.slice(1)) - Number(b.phong.slice(1)));
  const tong = ds.reduce((s, h) => s + h.tong, 0);
  const daThu = ds.reduce((s, h) => s + h.da_thu, 0);
  const tiLe = tong ? Math.round((daThu / tong) * 100) : 0;

  return (
    <div>
      <div className="flex flex-wrap items-center gap-1.5">
        {kys.map((k) => (
          <button
            key={k}
            onClick={() => setChon(k)}
            className={cn("rounded-lg px-3 py-1 text-sm font-medium", ky === k ? "bg-teal-700 text-white" : "bg-stone-100 text-stone-600 hover:bg-stone-200")}
          >
            {tenKy(k)}
          </button>
        ))}
      </div>

      <div className="mt-3 rounded-xl bg-stone-50 p-3">
        <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
          <span className="text-stone-500">Đã thu</span>
          <span className="whitespace-nowrap">
            <b className="tabular-nums">{vnd(daThu)}</b> <span className="text-stone-400">/ {vnd(tong)}</span>
          </span>
        </div>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-stone-200">
          <div className="h-full rounded-full bg-gradient-to-r from-teal-600 to-emerald-500 transition-all" style={{ width: `${tiLe}%` }} />
        </div>
      </div>

      <ul className="mt-2 divide-y divide-stone-100">
        {ds.map((h) => {
          const tt = TRANG_THAI[h.trang_thai];
          const conLai = h.tong - h.da_thu;
          const link = state.link_hoa_don_goc + h.token;
          return (
            <li key={h.ma_hd}>
              <button className="flex w-full items-center gap-3 py-2.5 text-left" onClick={() => setMo(mo === h.ma_hd ? null : h.ma_hd)}>
                <PhongTag ma={h.phong} />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{h.ten_nguoi_thue}</span>
                  {h.trang_thai === "thu_mot_phan" && <span className="text-xs text-amber-700">còn thiếu {vnd(conLai)}</span>}
                </span>
                <span className="text-right">
                  <span className="block font-semibold tabular-nums">{vnd(h.tong)}</span>
                  <Badge tone={tt.tone}>{tt.ten}</Badge>
                </span>
                <ChevronDown className={cn("h-4 w-4 shrink-0 text-stone-400 transition", mo === h.ma_hd && "rotate-180")} />
              </button>
              {mo === h.ma_hd && (
                <div className="mb-3 rounded-xl bg-stone-50 p-3 text-sm">
                  <table className="w-full">
                    <tbody>
                      {h.dong.map((d) => (
                        <tr key={d.ma}>
                          <td className="py-0.5 text-stone-600">{d.mo_ta}</td>
                          <td className="py-0.5 text-right tabular-nums">{vnd(d.thanh_tien)}</td>
                        </tr>
                      ))}
                      <tr className="border-t border-stone-200 font-semibold">
                        <td className="pt-1.5">Tổng</td>
                        <td className="pt-1.5 text-right tabular-nums">{vnd(h.tong)}</td>
                      </tr>
                      {h.da_thu > 0 && (
                        <tr className="text-emerald-700">
                          <td>Đã thu</td>
                          <td className="text-right tabular-nums">−{vnd(h.da_thu)}</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                  <p className="mt-2 text-xs text-stone-500">
                    Mã chuyển khoản <span className="font-mono font-semibold text-stone-700">{h.ma_hd}</span>
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      onClick={async () => {
                        await navigator.clipboard.writeText(link);
                        setDaChep(h.ma_hd);
                      }}
                    >
                      {daChep === h.ma_hd ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                      {daChep === h.ma_hd ? "Đã chép link" : "Chép link gửi người thuê"}
                    </Button>
                    <a href={`/hoa-don?t=${h.token}`} target="_blank">
                      <Button size="sm" variant="secondary">
                        <ExternalLink className="h-4 w-4" /> Trang người thuê
                      </Button>
                    </a>
                    {h.trang_thai !== "da_thu" && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={async () => {
                          if (!confirm(`Xác nhận đã nhận tiền mặt ${vnd(conLai)} của ${h.phong}?`)) return;
                          await api(`/api/hoa-don/${h.ma_hd}/thu`, { body: { so_tien: conLai } });
                          await onXong();
                        }}
                      >
                        <Banknote className="h-4 w-4" /> Đã thu tiền mặt
                      </Button>
                    )}
                  </div>
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// ---------------- Phòng ----------------

export function PhongTab({ state }: { state: State }) {
  if (state.phong.length === 0)
    return (
      <Empty icon={<Users className="h-6 w-6" />} title="Chưa có phòng">
        Nhắn trợ lý, ví dụ: <i>“Nhà tôi có 8 phòng, 2tr5 một tháng, điện 3k5, nước 100k một người, wifi 50k”</i>.
      </Empty>
    );
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {state.phong.map((p) => {
        const dung = p.chi_so.dien != null ? p.chi_so.dien - p.chi_so_truoc.dien : null;
        return (
          <div key={p.ma} className="flex items-center gap-3 rounded-xl p-2.5 ring-1 ring-stone-900/5">
            <PhongTag ma={p.ma} />
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">{p.ten_nguoi_thue || <span className="text-stone-400">Phòng trống</span>}</p>
              <p className="flex items-center gap-1 text-xs text-stone-500">
                <Users className="h-3.5 w-3.5" /> {p.so_nguoi} người
                {p.gia_phong ? <> · giá riêng {vnd(p.gia_phong)}</> : null}
              </p>
            </div>
            <div className="text-right text-sm">
              <p className="flex items-center justify-end gap-1 text-xs text-stone-500">
                <Zap className="h-3.5 w-3.5" /> Điện
              </p>
              {dung != null ? (
                <p className="font-semibold tabular-nums">
                  {p.chi_so.dien!.toLocaleString("vi-VN")} <span className="font-normal text-stone-500">(+{dung})</span>
                </p>
              ) : (
                <Badge tone="amber">chưa chốt</Badge>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ---------------- Tiền về + biên lai ----------------

const KQ_BL = {
  khop: { ten: "Khớp tiền về thật", tone: "green", icon: ShieldCheck },
  chua_thay_tien_ve: { ten: "Chưa thấy tiền về — nghi biên lai giả", tone: "red", icon: TriangleAlert },
  khong_doc_duoc: { ten: "Không đọc được", tone: "gray", icon: Inbox },
} as const;

export function TienVeTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const [dang, setDang] = useState("");
  const [loi, setLoi] = useState("");

  async function giaLap(kieu: string) {
    setDang(kieu);
    setLoi("");
    try {
      await api("/api/demo/tien-ve", { body: { kieu } });
      await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang("");
    }
  }

  return (
    <div className="space-y-4">
      {state.nha_tro.demo && (
        <div className="rounded-xl bg-sky-50 p-3 ring-1 ring-sky-200">
          <p className="text-sm font-medium text-sky-900">Giả lập tiền vào tài khoản</p>
          <p className="text-xs text-sky-800/80">Bản thật nhận tiền tự động qua SePay khi người thuê chuyển khoản.</p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {[
              ["dung_ma", "Chuyển đúng mã hóa đơn"],
              ["lon_xon", "Nội dung lộn xộn · AI khớp"],
              ["thieu", "Chuyển thiếu tiền"],
            ].map(([k, ten]) => (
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
                <span className={cn("mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl", g.trang_thai === "da_khop" ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700")}>
                  <Banknote className="h-4.5 w-4.5" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="font-semibold tabular-nums text-emerald-700">+{vnd(g.so_tien)}</p>
                  <p className="truncate text-sm text-stone-600">“{g.noi_dung}”</p>
                  <p className="text-xs text-stone-400">
                    {g.thoi_gian} · {g.nguon === "sepay" ? "SePay" : g.nguon === "gia_lap" ? "giả lập" : "dữ liệu mẫu"}
                    {g.ghi_chu && <span className="text-amber-700"> · {g.ghi_chu}</span>}
                  </p>
                </div>
                {g.trang_thai === "da_khop" ? <Badge tone="green">Đã khớp</Badge> : <Badge tone="amber">Chưa khớp</Badge>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h3 className="mb-1 text-sm font-semibold text-stone-500">Biên lai người thuê gửi</h3>
        {state.bien_lai.length === 0 ? (
          <p className="rounded-xl bg-stone-50 p-3 text-sm text-stone-500">
            Người thuê gửi biên lai qua link hóa đơn. Hệ thống đối chiếu với tiền về thật để phát hiện biên lai giả.
          </p>
        ) : (
          <ul className="divide-y divide-stone-100">
            {state.bien_lai.map((b) => {
              const kq = KQ_BL[b.ket_qua];
              return (
                <li key={b.id} className="flex items-start gap-3 py-2.5">
                  <PhongTag ma={b.phong} />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm">
                      Biên lai ghi <b>{typeof b.doc_duoc.so_tien === "number" ? vnd(b.doc_duoc.so_tien) : "?"}</b>
                      {b.doc_duoc.ngan_hang ? <span className="text-stone-500"> · {String(b.doc_duoc.ngan_hang)}</span> : null}
                    </p>
                    <Badge tone={kq.tone} className="mt-1">
                      <kq.icon className="h-3.5 w-3.5" /> {kq.ten}
                    </Badge>
                    {b.doc_duoc.dau_hieu_bat_thuong ? (
                      <p className="mt-1 text-xs text-red-700">AI nhận xét: {String(b.doc_duoc.dau_hieu_bat_thuong)}</p>
                    ) : null}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}

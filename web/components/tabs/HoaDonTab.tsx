"use client";

import { Banknote, Check, ChevronDown, Copy, ExternalLink, Receipt } from "lucide-react";
import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import { tenKy, vnd } from "@/lib/format";
import type { State } from "@/lib/types";
import { Badge, Button, Empty, PhongTag, cn } from "../ui";

const TRANG_THAI = {
  da_thu: { ten: "Đã thu", tone: "green" },
  thu_mot_phan: { ten: "Thu một phần", tone: "amber" },
  chua_thu: { ten: "Chưa thu", tone: "gray" },
} as const;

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

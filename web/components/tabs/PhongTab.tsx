"use client";

import { Users, Zap } from "lucide-react";
import { vnd } from "@/lib/format";
import type { State } from "@/lib/types";
import { Badge, Empty, PhongTag } from "../ui";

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

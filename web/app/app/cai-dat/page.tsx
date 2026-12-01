"use client";

import { Check, Copy, LogOut } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { TaiKhoanNhanTien } from "@/components/tabs/TienVeTab";
import { Button, TieuDe } from "@/components/ui";
import { API_URL, api } from "@/lib/api";
import { usd, vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";

type BangGia = {
  gia_phong: number;
  don_gia_dien: number;
  cach_tinh_nuoc: "theo_khoi" | "theo_nguoi";
  don_gia_nuoc: number;
  phi_co_dinh?: { ten: string; so_tien: number; theo_nguoi?: boolean; tinh_theo?: "phong" | "nguoi" | "so_luong"; don_vi?: string | null }[];
  lam_tron_boi_so?: number;
};
type ChiPhi = { usd_uoc_tinh: number; so_lan_goi: number; nguong_usd: number };

function Muc({ ten, children }: { ten: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-3 border-b border-stone-200 py-6 md:grid-cols-[220px_minmax(0,1fr)]">
      <h2 className="font-bien text-2xl font-semibold leading-tight">{ten}</h2>
      <div className="min-w-0">{children}</div>
    </section>
  );
}

export default function CaiDat() {
  const { state, taiLai, thoat } = useNhaTro();
  const bg = state.nha_tro.bang_gia as BangGia | null;
  const [chiPhi, setChiPhi] = useState<ChiPhi | null>(null);
  const [daChep, setDaChep] = useState(false);
  const webhook = `${API_URL}/webhooks/sepay`;

  useEffect(() => {
    let huy = false;
    api<ChiPhi>("/api/chi-phi")
      .then((c) => !huy && setChiPhi(c))
      .catch(() => {});
    return () => {
      huy = true;
    };
  }, []);

  const dong = bg
    ? [
        ["Tiền phòng", `${vnd(bg.gia_phong)}/tháng`],
        ["Điện", `${vnd(bg.don_gia_dien)}/số`],
        ["Nước", `${vnd(bg.don_gia_nuoc)}/${bg.cach_tinh_nuoc === "theo_khoi" ? "khối" : "người"}`],
        ...(bg.phi_co_dinh || []).map((f) => {
          const theo = f.tinh_theo ?? (f.theo_nguoi ? "nguoi" : "phong");
          const donVi = theo === "so_luong" ? `${f.don_vi || "chiếc"}, theo từng phòng` : theo === "nguoi" ? "người" : "phòng";
          return [f.ten, `${vnd(f.so_tien)}/${donVi}`];
        }),
        ["Làm tròn", bg.lam_tron_boi_so && bg.lam_tron_boi_so > 1 ? `đến ${vnd(bg.lam_tron_boi_so)}` : "không"],
      ]
    : [];

  return (
    <>
      <TieuDe ten="Cài đặt" mo_ta={state.nha_tro.ten} />

      <Muc ten="Tài khoản nhận tiền">
        <TaiKhoanNhanTien state={state} onXong={taiLai} />
      </Muc>

      <Muc ten="Bảng giá">
        {bg ? (
          <>
            <table className="w-full max-w-md text-[15px]">
              <tbody>
                {dong.map(([k, v]) => (
                  <tr key={k} className="border-b border-dashed border-stone-300">
                    <td className="whitespace-nowrap py-2 pr-4 align-top">{k}</td>
                    <td className="py-2 text-right font-medium tabular-nums">{v}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-2 text-sm text-stone-600">
              Muốn đổi giá, nhắn{" "}
              <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
                Trợ lý
              </Link>
              , ví dụ “tăng giá điện lên 3k8”.
            </p>
          </>
        ) : (
          <p className="text-stone-600">
            Chưa có bảng giá. Nhắn{" "}
            <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
              Trợ lý
            </Link>{" "}
            mô tả nhà trọ để thiết lập.
          </p>
        )}
      </Muc>

      <Muc ten="Tự nhận tiền (SePay)">
        <p className="text-[15px] text-stone-700">
          Gắn địa chỉ này vào webhook của SePay để tiền chuyển vào tài khoản tự khớp với hóa đơn theo mã trong nội dung chuyển khoản.
        </p>
        <div className="mt-2 flex max-w-xl items-center gap-2 rounded-md border border-stone-300 bg-stone-50 px-3 py-2">
          <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap text-sm">{webhook}</code>
          <button
            title="Chép"
            onClick={async () => {
              await navigator.clipboard.writeText(webhook);
              setDaChep(true);
            }}
            className="grid h-8 w-8 shrink-0 place-items-center rounded hover:bg-stone-200"
          >
            {daChep ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
          </button>
        </div>
      </Muc>

      <Muc ten="Chi phí AI">
        {chiPhi ? (
          <>
            <p className="font-bien text-3xl font-semibold tabular-nums">
              {usd(chiPhi.usd_uoc_tinh)} <span className="text-lg text-stone-500">/ ngưỡng {usd(chiPhi.nguong_usd)}</span>
            </p>
            <p className="text-sm text-stone-600">{chiPhi.so_lan_goi.toLocaleString("vi-VN")} lần gọi mô hình trên AWS (toàn hệ thống). Chạm ngưỡng thì trợ lý tạm dừng.</p>
          </>
        ) : (
          <p className="text-stone-600">Đang tải…</p>
        )}
      </Muc>

      <div className="py-6">
        <Button variant="secondary" onClick={thoat}>
          <LogOut className="h-4 w-4" /> Đăng xuất
        </Button>
      </div>
    </>
  );
}

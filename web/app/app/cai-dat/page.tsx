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

// Mỗi mục cài đặt là một thẻ giấy; hai cột trên màn rộng (bảng giá bên trái, các mục còn lại bên phải)
function Muc({ ten, children, className }: { ten: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={`giay-cotton-phang min-w-0 px-6 py-6 ${className ?? ""}`}>
      <h2 className="mb-4 font-bien text-[1.75rem] leading-tight">{ten}</h2>
      {children}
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
      <TieuDe ten="Cài đặt" mo_ta={state.nha_tro.ten}>
        <Button variant="secondary" onClick={thoat}>
          <LogOut className="h-4 w-4" /> Đăng xuất
        </Button>
      </TieuDe>

      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
      <Muc ten="Bảng giá" className="xl:row-span-3">
        {bg ? (
          <>
            <table className="w-full text-base">
              <tbody>
                {dong.map(([k, v]) => (
                  <tr key={k} className="border-b border-dashed border-vach">
                    <td className="whitespace-nowrap py-3 pr-4 align-top">{k}</td>
                    <td className="py-3 text-right font-semibold tabular-nums">{v}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-4 text-[15px] text-muc-2">
              Muốn đổi giá, nhắn{" "}
              <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
                Trợ lý
              </Link>
              , ví dụ “tăng giá điện lên 3k8”.
            </p>
          </>
        ) : (
          <p className="text-muc-2">
            Chưa có bảng giá. Nhắn{" "}
            <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
              Trợ lý
            </Link>{" "}
            mô tả nhà trọ để thiết lập.
          </p>
        )}
      </Muc>

      <Muc ten="Tài khoản nhận tiền">
        <TaiKhoanNhanTien state={state} onXong={taiLai} />
      </Muc>

      <Muc ten="Tự nhận tiền (SePay)">
        <p className="text-[15px] text-muc-2">
          Gắn địa chỉ này vào webhook của SePay để tiền chuyển vào tài khoản tự khớp với hóa đơn theo mã trong nội dung chuyển khoản.
        </p>
        <div className="ranh mt-3 flex items-center gap-2 px-3 py-2">
          <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap text-sm">{webhook}</code>
          <button
            title="Chép"
            onClick={async () => {
              await navigator.clipboard.writeText(webhook);
              setDaChep(true);
            }}
            className="grid h-8 w-8 shrink-0 place-items-center rounded hover:bg-vach"
          >
            {daChep ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
          </button>
        </div>
      </Muc>

      <Muc ten="Chi phí AI">
        {chiPhi ? (
          <>
            <p className="font-bien text-3xl font-semibold tabular-nums">
              {usd(chiPhi.usd_uoc_tinh)} <span className="text-lg text-muc-3">/ ngưỡng {usd(chiPhi.nguong_usd)}</span>
            </p>
            <p className="text-sm text-muc-2">{chiPhi.so_lan_goi.toLocaleString("vi-VN")} lần gọi mô hình trên AWS (toàn hệ thống). Chạm ngưỡng thì trợ lý tạm dừng.</p>
          </>
        ) : (
          <p className="text-muc-2">Đang tải…</p>
        )}
      </Muc>

      </div>
    </>
  );
}

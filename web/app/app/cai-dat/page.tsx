"use client";

import { LogOut } from "lucide-react";
import Link from "next/link";
import FormChuTro from "@/components/FormChuTro";
import { FormDoiMatKhau, FormMaKhoiPhuc } from "@/components/FormTaiKhoan";
import { TaiKhoanNhanTien } from "@/components/tabs/TienVeTab";
import { Button, TieuDe } from "@/components/ui";
import { vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";

type BangGia = {
  gia_phong: number;
  don_gia_dien: number;
  cach_tinh_nuoc: "theo_khoi" | "theo_nguoi";
  don_gia_nuoc: number;
  phi_co_dinh?: { ten: string; so_tien: number; theo_nguoi?: boolean; tinh_theo?: "phong" | "nguoi" | "so_luong"; don_vi?: string | null }[];
  lam_tron_boi_so?: number;
};

// Mỗi mục cài đặt là một thẻ giấy; hai cột trên màn rộng: trái là bảng giá và mật khẩu, phải là thông tin chủ trọ và nhận tiền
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
      <div className="flex min-w-0 flex-col gap-6">
      <Muc ten="Bảng giá">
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

      <Muc ten="Đổi mật khẩu">
        <FormDoiMatKhau tenDn={state.nha_tro.ten_dang_nhap} thuNghiem={state.nha_tro.thu_nghiem} />
      </Muc>

      <Muc ten="Mã khôi phục">
        <FormMaKhoiPhuc tenDn={state.nha_tro.ten_dang_nhap} thuNghiem={state.nha_tro.thu_nghiem} />
      </Muc>
      </div>

      <div className="flex min-w-0 flex-col gap-6">
      <Muc ten="Thông tin chủ trọ (in trên hợp đồng)">
        <FormChuTro dau={state.nha_tro.chu_tro} onXong={taiLai} />
      </Muc>

      <Muc ten="Tài khoản nhận tiền">
        <TaiKhoanNhanTien state={state} onXong={taiLai} />
      </Muc>
      </div>
      </div>
    </>
  );
}

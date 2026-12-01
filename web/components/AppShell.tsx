"use client";

import { ChartColumn, ClipboardCheck, DoorOpen, LayoutGrid, LogOut, Menu, MessageSquareText, Receipt, Settings, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { use, useState, type ReactNode } from "react";
import { browser } from "react-dom";
import { kyThuong } from "@/lib/format";
import { NhaTroProvider, tongHop, useNhaTro } from "@/lib/nha-tro";
import { Logo, cn } from "./ui";

type Muc = { href: string; ten: string; icon: typeof Receipt; dem?: (t: ReturnType<typeof tongHop>) => number };

export const MUC: Muc[] = [
  { href: "/app", ten: "Tổng quan", icon: LayoutGrid },
  { href: "/app/tro-ly", ten: "Trợ lý", icon: MessageSquareText },
  { href: "/app/duyet", ten: "Chờ duyệt", icon: ClipboardCheck, dem: (t) => t.soNhap },
  { href: "/app/hoa-don", ten: "Hóa đơn", icon: Receipt },
  { href: "/app/so-thu", ten: "Sổ thu", icon: ChartColumn },
  // "Tiền về" (giao dịch SePay) ẩn từ 01/12: người thuê gửi biên lai, chủ trọ duyệt ở Chờ duyệt. Trang /app/tien-ve vẫn còn.
  { href: "/app/phong", ten: "Phòng", icon: DoorOpen },
  { href: "/app/cai-dat", ten: "Cài đặt", icon: Settings },
];
// Thanh dưới đáy điện thoại: 4 mục hay dùng + "Thêm"
const DUOI_DAY = ["/app", "/app/tro-ly", "/app/duyet", "/app/hoa-don"];

function dangMo(path: string, href: string) {
  const p = path.replace(/\/$/, "") || "/";
  return href === "/app" ? p === "/app" : p === href || p.startsWith(href + "/");
}

function DemSo({ n, sang }: { n: number; sang?: boolean }) {
  if (!n) return null;
  return (
    <span className={cn("ml-auto grid h-5 min-w-5 place-items-center rounded px-1 text-xs font-semibold leading-none tabular-nums", sang ? "bg-muc text-giay" : "bg-muc text-giay")}>
      {n}
    </span>
  );
}

function Khung({ children }: { children: ReactNode }) {
  const { state, thoat } = useNhaTro();
  const path = usePathname();
  const t = tongHop(state);
  const [moThem, setMoThem] = useState(false);

  return (
    <div className="flex min-h-dvh flex-1">
      {/* Máy tính: cột điều hướng nền trung tính; xanh biển số chỉ cho logo và mục đang mở */}
      {/* Coral: thanh bên là mặt bàn nỉ; mục đang mở là một thẻ cotton đặt trên bàn */}
      {/* Rộng 288px, tên nhà trọ căn giữa, các mục điều hướng đặt giữa chiều cao (theo yêu cầu: rộng, chữ to, viết hoa) */}
      <aside className="ban sticky top-0 hidden h-dvh w-72 shrink-0 flex-col border-r border-vach lg:flex print:hidden">
        <div className="border-b border-vach px-6 pb-6 pt-8 text-center">
          <Logo className="text-[2rem]" />
          <p className="mx-auto mt-5 line-clamp-2 max-w-[22ch] text-lg font-semibold leading-snug">{state.nha_tro.ten}</p>
          <p className="mt-0.5 text-[15px] text-muc-2">Kỳ thu {kyThuong(state.ky_hien_tai)}</p>
          {state.nha_tro.thu_nghiem && <p className="mt-1 text-xs text-muc-3">Tài khoản thử nghiệm, dữ liệu giả</p>}
        </div>
        <nav className="flex flex-1 flex-col justify-center gap-1.5 overflow-y-auto px-4 py-6">
          {MUC.map((m) => {
            const mo = dangMo(path, m.href);
            return (
              <Link
                key={m.href}
                href={m.href}
                className={cn(
                  // Ink: trạng thái là nền nhạt, cùng một độ đậm chữ; không tô màu chính cho mục điều hướng
                  "flex items-center gap-3.5 rounded-[10px] px-4 py-3.5 text-base font-semibold uppercase",
                  mo ? "giay-cotton-phang text-in" : "text-muc-2 transition-colors duration-[120ms] hover:bg-mat-2/70 hover:text-muc",
                )}
              >
                <m.icon className="h-5 w-5 shrink-0" />
                {m.ten}
                <DemSo n={m.dem?.(t) ?? 0} sang={mo} />
              </Link>
            );
          })}
        </nav>
        <button onClick={thoat} className="mx-4 mb-5 flex items-center justify-center gap-3 rounded-[10px] border-t border-vach px-4 py-3.5 text-[15px] font-medium text-muc-2 transition-colors duration-[120ms] hover:bg-mat-2 hover:text-muc">
          <LogOut className="h-5 w-5" /> Đăng xuất
        </button>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Điện thoại: thanh trên */}
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-vach bg-giay/95 px-4 py-2.5 backdrop-blur lg:hidden print:hidden">
          <Logo className="text-base" />
          <div className="min-w-0 flex-1 text-right">
            <p className="truncate text-sm font-semibold leading-tight">{state.nha_tro.ten}</p>
            <p className="text-xs text-muc-2">Kỳ thu {kyThuong(state.ky_hien_tai)}</p>
          </div>
        </header>

        <main className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col px-4 pb-28 pt-5 sm:px-6 lg:px-12 lg:pb-10 lg:pt-10 print:p-0">{children}</main>
      </div>

      {/* Điện thoại: thanh dưới */}
      <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-vach bg-giay pb-[env(safe-area-inset-bottom)] lg:hidden print:hidden">
        <div className="mx-auto grid max-w-md grid-cols-5">
          {DUOI_DAY.map((href) => {
            const m = MUC.find((x) => x.href === href)!;
            const mo = dangMo(path, href);
            const n = m.dem?.(t) ?? 0;
            return (
              <Link key={href} href={href} className={cn("relative flex flex-col items-center gap-0.5 py-2 text-xs font-medium", mo ? "text-muc" : "text-muc-3")}>
                <m.icon className="h-[22px] w-[22px]" />
                {m.ten === "Chờ duyệt" ? "Duyệt" : m.ten}
                {n > 0 && <span className="absolute right-[20%] top-1 grid h-4 min-w-4 place-items-center rounded-full bg-muc px-1 text-[11px] font-semibold text-giay">{n}</span>}
              </Link>
            );
          })}
          <button type="button" onClick={() => setMoThem(true)} className="flex flex-col items-center gap-0.5 py-2 text-xs font-medium text-muc-3">
            <Menu className="h-[22px] w-[22px]" />
            Thêm
          </button>
        </div>
      </nav>

      {moThem && (
        <div className="fixed inset-0 z-40 bg-muc/40 lg:hidden" onClick={() => setMoThem(false)}>
          <div className="absolute inset-x-0 bottom-0 rounded-t-xl bg-giay p-4 pb-[calc(1rem+env(safe-area-inset-bottom))]" onClick={(e) => e.stopPropagation()}>
            <div className="mb-2 flex items-center justify-between">
              <p className="font-bien text-2xl font-semibold">Mục khác</p>
              <button onClick={() => setMoThem(false)} className="grid h-10 w-10 place-items-center rounded-md hover:bg-mat-2" title="Đóng">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {MUC.filter((m) => !DUOI_DAY.includes(m.href)).map((m) => (
                <Link
                  key={m.href}
                  href={m.href}
                  onClick={() => setMoThem(false)}
                  className="flex items-center gap-3 rounded-md border border-vach px-3 py-3 font-medium"
                >
                  <m.icon className="h-5 w-5 text-muc-2" />
                  {m.ten}
                  <DemSo n={m.dem?.(t) ?? 0} />
                </Link>
              ))}
              <button onClick={thoat} className="flex items-center gap-3 rounded-md border border-vach px-3 py-3 font-medium text-muc-2">
                <LogOut className="h-5 w-5" /> Đăng xuất
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AppShell({ children }: { children: ReactNode }) {
  use(browser("Phiên đăng nhập lưu trong localStorage."));
  return (
    <NhaTroProvider
      choTai={(loi) => (
        <div className="grid flex-1 place-items-center p-10 text-muc-2">
          <div className="flex items-center gap-3">
            <span className="h-5 w-5 animate-spin rounded-full border-2 border-bien-700 border-t-transparent" />
            {loi || "Đang mở sổ nhà trọ…"}
          </div>
        </div>
      )}
    >
      <Khung>{children}</Khung>
    </NhaTroProvider>
  );
}

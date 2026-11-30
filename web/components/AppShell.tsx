"use client";

import { ClipboardCheck, DoorOpen, Gauge, LayoutGrid, LogOut, Menu, MessageSquareText, Receipt, Settings, Wallet, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { use, useState, type ReactNode } from "react";
import { browser } from "react-dom";
import { tenKy } from "@/lib/format";
import { NhaTroProvider, tongHop, useNhaTro } from "@/lib/nha-tro";
import { Logo, cn } from "./ui";

type Muc = { href: string; ten: string; icon: typeof Receipt; dem?: (t: ReturnType<typeof tongHop>) => number };

export const MUC: Muc[] = [
  { href: "/app", ten: "Tổng quan", icon: LayoutGrid },
  { href: "/app/tro-ly", ten: "Trợ lý", icon: MessageSquareText },
  { href: "/app/chot-so", ten: "Chốt số", icon: Gauge, dem: (t) => t.chuaChot },
  { href: "/app/duyet", ten: "Chờ duyệt", icon: ClipboardCheck, dem: (t) => t.soNhap },
  { href: "/app/hoa-don", ten: "Hóa đơn", icon: Receipt },
  { href: "/app/tien-ve", ten: "Tiền về", icon: Wallet, dem: (t) => t.gdChuaKhop },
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
    <span className={cn("ml-auto grid h-5 min-w-5 place-items-center rounded px-1 font-bien text-sm font-bold leading-none", sang ? "bg-white text-bien-800" : "bg-dau text-white")}>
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
      {/* Máy tính: cột điều hướng xanh biển số, sát mép trái */}
      <aside className="sticky top-0 hidden h-dvh w-60 shrink-0 flex-col bg-bien-700 text-white lg:flex">
        <div className="px-5 pb-4 pt-5">
          <Logo sang />
          <p className="mt-4 truncate font-semibold">{state.nha_tro.ten}</p>
          <p className="text-sm text-bien-100">Kỳ {tenKy(state.ky_hien_tai).toLowerCase()}</p>
          {state.nha_tro.thu_nghiem && <p className="mt-1 text-xs text-bien-100">Tài khoản thử nghiệm · dữ liệu giả</p>}
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3">
          {MUC.map((m) => {
            const mo = dangMo(path, m.href);
            return (
              <Link
                key={m.href}
                href={m.href}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2.5 text-[15px] font-medium",
                  mo ? "bg-white text-bien-800" : "text-bien-50 hover:bg-bien-800",
                )}
              >
                <m.icon className="h-[18px] w-[18px]" />
                {m.ten}
                <DemSo n={m.dem?.(t) ?? 0} sang={!mo} />
              </Link>
            );
          })}
        </nav>
        <button onClick={thoat} className="m-3 flex items-center gap-3 rounded-md px-3 py-2.5 text-[15px] text-bien-100 hover:bg-bien-800">
          <LogOut className="h-[18px] w-[18px]" /> Đăng xuất
        </button>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Điện thoại: thanh trên */}
        <header className="sticky top-0 z-30 flex items-center gap-3 bg-bien-700 px-4 py-2.5 text-white lg:hidden">
          <Logo sang className="text-base" />
          <div className="min-w-0 flex-1 text-right">
            <p className="truncate text-sm font-semibold leading-tight">{state.nha_tro.ten}</p>
            <p className="text-xs text-bien-100">Kỳ {tenKy(state.ky_hien_tai).toLowerCase()}</p>
          </div>
        </header>

        <main className="mx-auto w-full max-w-5xl flex-1 px-4 pb-28 pt-5 sm:px-6 lg:px-10 lg:pb-10 lg:pt-8">{children}</main>
      </div>

      {/* Điện thoại: thanh dưới */}
      <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-stone-200 bg-white pb-[env(safe-area-inset-bottom)] lg:hidden">
        <div className="mx-auto grid max-w-md grid-cols-5">
          {DUOI_DAY.map((href) => {
            const m = MUC.find((x) => x.href === href)!;
            const mo = dangMo(path, href);
            const n = m.dem?.(t) ?? 0;
            return (
              <Link key={href} href={href} className={cn("relative flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium", mo ? "text-bien-700" : "text-stone-600")}>
                <m.icon className="h-[22px] w-[22px]" />
                {m.ten === "Chờ duyệt" ? "Duyệt" : m.ten}
                {n > 0 && <span className="absolute right-[20%] top-1 grid h-4 min-w-4 place-items-center rounded bg-dau px-1 text-[10px] font-bold text-white">{n}</span>}
              </Link>
            );
          })}
          <button onClick={() => setMoThem(true)} className="flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium text-stone-600">
            <Menu className="h-[22px] w-[22px]" />
            Thêm
          </button>
        </div>
      </nav>

      {moThem && (
        <div className="fixed inset-0 z-40 bg-black/40 lg:hidden" onClick={() => setMoThem(false)}>
          <div className="absolute inset-x-0 bottom-0 rounded-t-xl bg-white p-4 pb-[calc(1rem+env(safe-area-inset-bottom))]" onClick={(e) => e.stopPropagation()}>
            <div className="mb-2 flex items-center justify-between">
              <p className="font-bien text-2xl font-semibold">Mục khác</p>
              <button onClick={() => setMoThem(false)} className="grid h-10 w-10 place-items-center rounded-md hover:bg-stone-100" title="Đóng">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {MUC.filter((m) => !DUOI_DAY.includes(m.href)).map((m) => (
                <Link
                  key={m.href}
                  href={m.href}
                  onClick={() => setMoThem(false)}
                  className="flex items-center gap-3 rounded-md border border-stone-200 px-3 py-3 font-medium"
                >
                  <m.icon className="h-5 w-5 text-bien-700" />
                  {m.ten}
                  <DemSo n={m.dem?.(t) ?? 0} />
                </Link>
              ))}
              <button onClick={thoat} className="flex items-center gap-3 rounded-md border border-stone-200 px-3 py-3 font-medium text-stone-700">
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
        <div className="grid flex-1 place-items-center p-10 text-stone-600">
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

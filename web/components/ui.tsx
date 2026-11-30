// Thành phần giao diện dùng chung. Hình ảnh lấy từ đồ vật của nhà trọ Việt Nam:
// biển số phòng tráng men xanh, mặt số công tơ điện, con dấu mực đỏ. Xem phần chú thích đầu app/globals.css.

import type { ReactNode } from "react";

export function cn(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

/** Khối nội dung: nền trắng, viền mảnh, không đổ bóng lớn. */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("rounded-lg border border-stone-200 bg-white", className)}>{children}</div>;
}

const TONE = {
  green: "bg-emerald-50 text-emerald-800 ring-emerald-700/25",
  amber: "bg-amber-50 text-amber-900 ring-amber-700/25",
  red: "bg-red-50 text-dau ring-dau/30",
  gray: "bg-stone-100 text-stone-700 ring-stone-500/20",
  teal: "bg-bien-50 text-bien-800 ring-bien-700/20",
  sky: "bg-bien-50 text-bien-800 ring-bien-700/20",
} as const;

export function Badge({ tone = "gray", children, className }: { tone?: keyof typeof TONE; children: ReactNode; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded px-1.5 py-0.5 text-xs font-medium ring-1 ring-inset", TONE[tone], className)}>
      {children}
    </span>
  );
}

const BTN = {
  primary: "bg-bien-700 text-white hover:bg-bien-800",
  secondary: "bg-white text-muc ring-1 ring-inset ring-stone-300 hover:bg-stone-50",
  ghost: "text-stone-700 hover:bg-stone-100",
  dark: "bg-muc text-white hover:bg-black",
} as const;

export function Button({
  variant = "primary",
  size = "md",
  className,
  ...p
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof BTN; size?: "sm" | "md" | "lg" }) {
  return (
    <button
      {...p}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-bien-600 disabled:cursor-not-allowed disabled:opacity-50",
        size === "sm" && "min-h-9 px-3 py-1.5 text-sm",
        size === "md" && "min-h-10 px-4 py-2 text-sm",
        size === "lg" && "min-h-12 px-6 py-3 text-base",
        BTN[variant],
        className,
      )}
    />
  );
}

/** Biển số phòng: nền xanh tráng men, viền trắng bên trong, chữ đứng. */
export function PhongTag({ ma, className, lon }: { ma: string; className?: string; lon?: boolean }) {
  return (
    <span
      className={cn(
        "inline-grid shrink-0 place-items-center rounded-[5px] bg-bien-700 font-bien font-semibold leading-none text-white shadow-[inset_0_0_0_2px_#1747a6,inset_0_0_0_3.5px_#fff]",
        lon ? "h-16 min-w-20 px-3 text-4xl" : "h-9 min-w-11 px-1.5 text-lg",
        className,
      )}
    >
      {ma}
    </span>
  );
}

/** Mặt số công tơ: mỗi chữ số một ô trắng trên nền đen; `do` = các ô phần lẻ màu đỏ. */
export function CongTo({ so, oToiThieu = 5, do: soDo, nho, className }: { so: number | null; oToiThieu?: number; do?: string; nho?: boolean; className?: string }) {
  const chu = so == null ? "".padStart(oToiThieu, "–") : String(so).padStart(oToiThieu, "0");
  return (
    <span className={cn("inline-flex items-stretch gap-px rounded-[3px] bg-cong-to p-[3px] font-bien font-semibold leading-none", className)} aria-label={so == null ? "chưa có" : String(so)}>
      {[...chu].map((c, i) => (
        <span key={i} className={cn("grid place-items-center rounded-[2px] bg-white text-cong-to", nho ? "h-6 w-[18px] text-base" : "h-8 w-6 text-xl")}>
          {c}
        </span>
      ))}
      {soDo != null &&
        [...soDo].map((c, i) => (
          <span key={`d${i}`} className={cn("grid place-items-center rounded-[2px] bg-dau text-white", nho ? "h-6 w-[18px] text-base" : "h-8 w-6 text-xl")}>
            {c}
          </span>
        ))}
    </span>
  );
}

const DAU = {
  da_thu: { chu: "ĐÃ THU", lop: "text-emerald-700 border-emerald-700" },
  thu_mot_phan: { chu: "THU MỘT PHẦN", lop: "text-amber-700 border-amber-700" },
  chua_thu: { chu: "CHƯA THU", lop: "text-dau border-dau" },
} as const;

/** Con dấu trạng thái hóa đơn, đóng hơi nghiêng như dấu mực. */
export function ConDau({ trangThai, className }: { trangThai: keyof typeof DAU; className?: string }) {
  const d = DAU[trangThai];
  return (
    <span className={cn("inline-block -rotate-6 whitespace-nowrap rounded-[3px] border-2 px-1.5 py-px font-bien text-[13px] font-bold leading-tight tracking-wide opacity-90", d.lop, className)}>
      {d.chu}
    </span>
  );
}

/** Tiêu đề trang: tên to dáng chữ biển số, một dòng mô tả, nút thao tác bên phải. */
export function TieuDe({ ten, mo_ta, children }: { ten: ReactNode; mo_ta?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b-2 border-muc pb-3">
      <div className="min-w-0">
        <h1 className="font-bien text-4xl font-semibold leading-none sm:text-[44px]">{ten}</h1>
        {mo_ta && <p className="mt-2 text-[15px] text-stone-600">{mo_ta}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

export function Stat({ label, value, hint, icon, tone = "default" }: { label: string; value: string; hint?: string; icon?: ReactNode; tone?: "default" | "warn" | "good" }) {
  return (
    <div className="min-w-0 border-l-4 border-stone-200 py-1 pl-3" style={{ borderColor: tone === "warn" ? "#d1242f" : tone === "good" ? "#047857" : undefined }}>
      <p className="flex items-center gap-1.5 text-sm text-stone-600">
        {icon}
        {label}
      </p>
      <p className="mt-0.5 font-bien text-3xl font-semibold leading-tight tabular-nums">{value}</p>
      {hint && <p className="text-sm text-stone-500">{hint}</p>}
    </div>
  );
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <span className="grid h-12 w-12 place-items-center rounded-lg border border-stone-200 text-stone-500">{icon}</span>
      <p className="mt-3 font-medium">{title}</p>
      {children && <div className="mt-1 max-w-sm text-sm text-stone-600">{children}</div>}
    </div>
  );
}

/** Logo: một biển số nhà "Trọ Nhàn". */
export function Logo({ className, sang }: { className?: string; sang?: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-[5px] px-2.5 py-1 font-bien text-xl font-bold leading-none tracking-wide",
        sang ? "bg-white text-bien-700 shadow-[inset_0_0_0_2px_#fff,inset_0_0_0_3.5px_#1747a6]" : "bg-bien-700 text-white shadow-[inset_0_0_0_2px_#1747a6,inset_0_0_0_3.5px_#fff]",
        className,
      )}
    >
      TRỌ NHÀN
    </span>
  );
}

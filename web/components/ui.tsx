// Thành phần giao diện dùng chung, theo theme Coral của Hallmark (xem đầu app/globals.css):
// giấy xám ấm; bản ghi là giấy cotton có mép sáng bên trái; nút là thẻ in nổi; san hô CHỈ cho con dấu "Đã thu" ép vào giấy.
// Tên component giữ như cũ để mọi màn hình đổi hệ thống mà không đổi lời gọi.

import type { ReactNode } from "react";

export function cn(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

/** Tờ giấy cotton nằm phẳng trên màn hình làm việc (một bản ghi, một khung). */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("giay-cotton-phang", className)}>{children}</div>;
}

// Coral: trạng thái là viền mực; không màu nền nào khác
const TONE = {
  green: "ring-1 ring-inset ring-muc text-muc",
  amber: "ring-1 ring-inset ring-vach-dam text-muc-2",
  red: "ring-1 ring-inset ring-muc text-muc",
  gray: "ring-1 ring-inset ring-vach-dam text-muc-2",
  teal: "ring-1 ring-inset ring-vach-dam text-muc-2",
  sky: "ring-1 ring-inset ring-vach-dam text-muc-2",
} as const;

export function Badge({ tone = "gray", children, className }: { tone?: keyof typeof TONE; children: ReactNode; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded-[6px] px-2 py-0.5 text-xs font-medium", TONE[tone], className)}>
      {children}
    </span>
  );
}

const BTN = {
  primary: "nut-the nut-muc",
  secondary: "nut-the nut-cotton",
  ghost: "text-muc-2 transition-colors duration-[120ms] hover:bg-mat-2 hover:text-muc",
  dark: "nut-the nut-muc",
} as const;

export function Button({
  variant = "primary",
  size = "md",
  className,
  ...p
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof BTN; size?: "sm" | "md" | "lg" }) {
  return (
    <button
      type="button"
      {...p}
      className={cn(
        // thẻ in nổi, bo 8px; ứng dụng 32 đến 40px, trang giới thiệu 48px; tắt bằng 3 kênh (mờ, con trỏ, thuộc tính)
        "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-[8px] font-medium disabled:cursor-not-allowed disabled:opacity-55",
        size === "sm" && "min-h-8 px-3 text-sm",
        size === "md" && "min-h-10 px-4 text-sm",
        size === "lg" && "min-h-12 px-6 text-base",
        BTN[variant],
        className,
      )}
    />
  );
}

/** Mã phòng: chữ 600, rộng cố định để các dòng thẳng cột. */
export function PhongTag({ ma, className, lon }: { ma: string; className?: string; lon?: boolean }) {
  return (
    <span className={cn("inline-block shrink-0 font-bien leading-none", lon ? "min-w-16 text-4xl" : "min-w-9 text-lg", className)}>
      {ma}
    </span>
  );
}

/** Chỉ số đồng hồ: con số theo cột, Geist Mono. `do` = phần lẻ (chữ số đỏ trên công tơ), in nhỏ và mờ sau dấu phẩy. */
export function CongTo({ so, do: soDo, nho, className }: { so: number | null; oToiThieu?: number; do?: string; nho?: boolean; className?: string }) {
  return (
    <span className={cn("font-so tabular-nums leading-none", nho ? "text-[15px]" : "text-lg", className)} aria-label={so == null ? "chưa có" : String(so)}>
      {so == null ? "–" : so}
      {soDo != null && <span className="text-muc-3">,{soDo}</span>}
    </span>
  );
}

const DAU = {
  da_thu: "Đã thu",
  thu_mot_phan: "Thu một phần",
  chua_thu: "Chưa thu",
} as const;

/**
 * Trạng thái hóa đơn. "Đã thu" là trạng thái đã xong: con dấu san hô ép vào giấy (dấu ấn của theme).
 * Chưa thu / thu một phần: viền mực (Coral: trạng thái là viền mực, san hô chỉ cho việc đã xong).
 */
export function ConDau({ trangThai, className, lon }: { trangThai: keyof typeof DAU; className?: string; lon?: boolean }) {
  if (trangThai === "da_thu") {
    // cỡ lớn: ép mực loang (bộ lọc); cỡ nhỏ trong danh sách: mực san hô liền, đậm, đủ tương phản để đọc
    return lon ? (
      <span className={cn("dau-ep whitespace-nowrap text-4xl leading-none", className)}>Đã thu</span>
    ) : (
      <span className={cn("inline-block -rotate-3 whitespace-nowrap text-[15px] font-semibold leading-none text-da-thu", className)}>Đã thu</span>
    );
  }
  return (
    <span
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap rounded-[6px] px-2 py-0.5 text-xs font-medium",
        trangThai === "chua_thu" ? "text-muc ring-1 ring-inset ring-muc" : "text-muc-2 ring-1 ring-inset ring-vach-dam",
        className,
      )}
    >
      {DAU[trangThai]}
    </span>
  );
}

/** Tiêu đề màn hình: chữ 600, một dòng mô tả, thao tác bên phải. */
export function TieuDe({ ten, mo_ta, children }: { ten: ReactNode; mo_ta?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="font-bien text-[2.25rem] leading-[1.04] sm:text-[2.875rem]">{ten}</h1>
        {mo_ta && <p className="mt-2 text-base text-muc-2">{mo_ta}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

/** Con số: nhãn nhỏ, số lớn chữ 600; san hô chỉ khi con số nghĩa là đã thu xong. */
export function Stat({ label, value, hint, icon, tone = "default" }: { label: string; value: string; hint?: string; icon?: ReactNode; tone?: "default" | "warn" | "good" }) {
  return (
    <div className="min-w-0">
      <p className="flex items-center gap-1.5 text-[15px] font-medium text-muc-2">
        {icon}
        {label}
      </p>
      <p className={cn("mt-2 font-bien text-[1.75rem] leading-none tabular-nums sm:text-[2.375rem]", tone === "good" ? "text-da-thu" : "text-muc")}>{value}</p>
      {hint && <p className="mt-1.5 text-sm text-muc-3">{hint}</p>}
    </div>
  );
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      <span className="text-muc-3" aria-hidden="true">
        {icon}
      </span>
      <p className="mt-3 font-bien text-2xl">{title}</p>
      {children && <div className="mt-2 max-w-md text-base text-muc-2">{children}</div>}
    </div>
  );
}

/**
 * Dấu hình của Trọ Nhàn: mái nhà đặt trên hai dòng kẻ sổ ("sổ nhà trọ"), trên tấm mực bo góc; kèm chữ.
 * Vẽ bằng SVG theo token (tấm mực / chữ trên tấm mực), to nhỏ theo cỡ chữ của className. `sang`: dùng trên nền mực.
 */
export function DauHinh({ sang, className }: { sang?: boolean; className?: string }) {
  const nen = sang ? "var(--color-board-type)" : "var(--color-board)";
  const net = sang ? "var(--color-board)" : "var(--color-board-type)";
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={cn("h-[1.2em] w-[1.2em] shrink-0", className)}>
      <rect width="32" height="32" rx="8.5" fill={nen} />
      <path d="M8 15.5 16 8.8l8 6.7" fill="none" stroke={net} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M11 19.6h10M11 24h6.5" fill="none" stroke={net} strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}

/** Logo: dấu hình + chữ "Trọ Nhàn". */
export function Logo({ className, sang }: { className?: string; sang?: boolean }) {
  return (
    <span className={cn("inline-flex items-center gap-[0.38em] font-bien text-xl leading-none", className)}>
      <DauHinh sang={sang} />
      Trọ Nhàn
    </span>
  );
}

// Thành phần giao diện dùng chung, theo theme Ink của Hallmark (xem đầu app/globals.css):
// giấy trắng, mực không sắc, đường kẻ mảnh, nhãn trạng thái dạng viên; teal chỉ nghĩa là "đã vào" (đã thu, tiền về).
// Tên component giữ như cũ để mọi màn hình đổi hệ thống mà không đổi lời gọi.

import type { ReactNode } from "react";

export function cn(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

/** Mặt giấy có viền mảnh, không đổ bóng khi đứng yên (Ink: giấy luôn phẳng). */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("rounded-xl border border-vach bg-giay", className)}>{children}</div>;
}

// Nhãn chỉ mang trạng thái: vào = teal nhạt, chưa = viền rỗng, còn lại = giấy xám
const TONE = {
  green: "bg-xanh-nen text-xanh",
  amber: "bg-mat-2 text-muc-2",
  red: "text-muc-2 ring-1 ring-inset ring-vach",
  gray: "bg-mat-2 text-muc-2",
  teal: "bg-mat-2 text-muc-2",
  sky: "bg-mat-2 text-muc-2",
} as const;

export function Badge({ tone = "gray", children, className }: { tone?: keyof typeof TONE; children: ReactNode; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold", TONE[tone], className)}>
      {children}
    </span>
  );
}

const BTN = {
  primary: "bg-muc text-giay border border-muc hover:bg-muc-2",
  secondary: "bg-mat text-muc border border-vach hover:bg-mat-2",
  ghost: "text-muc-2 border border-transparent hover:bg-mat-2 hover:text-muc",
  dark: "bg-muc text-giay border border-muc hover:bg-muc-2",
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
        // chỉ chuyển màu; focus do base.css vẽ, hiện tức thì; tắt bằng 3 kênh (mờ, con trỏ, thuộc tính)
        "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-[10px] font-semibold transition-colors duration-[120ms] active:translate-y-px disabled:cursor-not-allowed disabled:opacity-55",
        size === "sm" && "min-h-8 px-3 text-sm",
        size === "md" && "min-h-10 px-4 text-sm",
        size === "lg" && "min-h-12 px-6 text-base",
        BTN[variant],
        className,
      )}
    />
  );
}

/** Mã phòng: chữ đậm, rộng cố định để các dòng thẳng cột. */
export function PhongTag({ ma, className, lon }: { ma: string; className?: string; lon?: boolean }) {
  return (
    <span className={cn("inline-block shrink-0 font-bien font-bold tabular-nums leading-none", lon ? "min-w-16 text-4xl" : "min-w-9 text-lg", className)}>
      {ma}
    </span>
  );
}

/** Chỉ số đồng hồ: con số so theo cột, chữ mono. `do` = phần lẻ (chữ số đỏ trên công tơ), in nhỏ và mờ sau dấu phẩy. */
export function CongTo({ so, do: soDo, nho, className }: { so: number | null; oToiThieu?: number; do?: string; nho?: boolean; className?: string }) {
  return (
    <span className={cn("font-so tabular-nums leading-none text-muc", nho ? "text-[15px]" : "text-lg", className)} aria-label={so == null ? "chưa có" : String(so)}>
      {so == null ? "–" : so}
      {soDo != null && <span className="text-muc-3">,{soDo}</span>}
    </span>
  );
}

const DAU = {
  da_thu: { chu: "Đã thu", lop: "bg-xanh-nen text-xanh" },
  thu_mot_phan: { chu: "Thu một phần", lop: "bg-mat-2 text-muc" },
  chua_thu: { chu: "Chưa thu", lop: "text-muc-2 ring-1 ring-inset ring-vach-dam" },
} as const;

/** Trạng thái hóa đơn dạng nhãn viên: đã thu = teal nhạt (đã vào), chưa thu = viền rỗng. */
export function ConDau({ trangThai, className }: { trangThai: keyof typeof DAU; className?: string }) {
  const d = DAU[trangThai];
  return <span className={cn("inline-flex items-center justify-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold", d.lop, className)}>{d.chu}</span>;
}

/** Tiêu đề màn hình: Epilogue 700, một dòng mô tả, thao tác bên phải. */
export function TieuDe({ ten, mo_ta, children }: { ten: ReactNode; mo_ta?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <h1 className="font-bien text-[2rem] leading-[1.05] sm:text-[2.4rem]">{ten}</h1>
        {mo_ta && <p className="mt-1.5 text-[15px] text-muc-3">{mo_ta}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

/** Con số trên giấy: nhãn nhỏ, số lớn Epilogue 700; teal chỉ khi con số nghĩa là "đã vào". */
export function Stat({ label, value, hint, icon, tone = "default" }: { label: string; value: string; hint?: string; icon?: ReactNode; tone?: "default" | "warn" | "good" }) {
  return (
    <div className="min-w-0">
      <p className="flex items-center gap-1.5 text-sm text-muc-3">
        {icon}
        {label}
      </p>
      <p className={cn("mt-1 font-bien text-[2rem] leading-none tabular-nums", tone === "good" ? "text-teal" : "text-muc")}>{value}</p>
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
      <p className="mt-2 font-semibold">{title}</p>
      {children && <div className="mt-1 max-w-sm text-sm text-muc-2">{children}</div>}
    </div>
  );
}

/** Tên sản phẩm (wordmark). */
export function Logo({ className }: { className?: string; sang?: boolean }) {
  return <span className={cn("font-bien text-xl font-bold leading-none tracking-[-0.03em]", className)}>Trọ Nhàn</span>;
}

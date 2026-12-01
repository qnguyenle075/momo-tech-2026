// Thành phần giao diện dùng chung. Hình ảnh lấy từ đồ vật của nhà trọ Việt Nam:
// biển số phòng tráng men xanh, mặt số công tơ điện, con dấu mực đỏ. Xem phần chú thích đầu app/globals.css.

import type { ReactNode } from "react";

export function cn(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

/** Khối nội dung: nền trắng, viền mảnh, không đổ bóng lớn. */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("rounded-lg border border-vach bg-giay", className)}>{children}</div>;
}

const TONE = {
  green: "bg-xanh-nen text-xanh ring-xanh/25",
  amber: "bg-vang-nen text-vang ring-vang/25",
  red: "bg-dau-nen text-dau ring-dau/30",
  gray: "bg-mat-2 text-muc-2 ring-vach-dam/20",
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
  primary: "bg-bien-700 text-tren-bien hover:bg-bien-800",
  secondary: "bg-giay text-muc ring-1 ring-inset ring-vach-dam hover:bg-mat",
  ghost: "text-muc-2 hover:bg-mat-2",
  dark: "bg-muc text-tren-bien hover:bg-muc-2",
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
        // chỉ chuyển màu (không transition all); focus do globals.css vẽ, hiện tức thì
        "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-md font-medium transition-colors active:translate-y-px disabled:cursor-not-allowed disabled:opacity-50",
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
        "inline-grid shrink-0 place-items-center rounded-[5px] bg-bien-700 font-bien font-semibold leading-none text-tren-bien shadow-[inset_0_0_0_2px_var(--color-bien-700),inset_0_0_0_3.5px_var(--color-tren-bien)]",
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
        <span key={i} className={cn("grid place-items-center rounded-[2px] bg-giay text-cong-to", nho ? "h-6 w-[18px] text-base" : "h-8 w-6 text-xl")}>
          {c}
        </span>
      ))}
      {soDo != null &&
        [...soDo].map((c, i) => (
          <span key={`d${i}`} className={cn("grid place-items-center rounded-[2px] bg-dau text-tren-bien", nho ? "h-6 w-[18px] text-base" : "h-8 w-6 text-xl")}>
            {c}
          </span>
        ))}
    </span>
  );
}

const DAU = {
  da_thu: { chu: "Đã thu", lop: "text-xanh border-xanh" },
  thu_mot_phan: { chu: "Thu một phần", lop: "text-vang border-vang" },
  chua_thu: { chu: "Chưa thu", lop: "text-dau border-dau" },
} as const;

/** Con dấu trạng thái hóa đơn, đóng hơi nghiêng như dấu mực. Chữ thường có hoa đầu, không giãn chữ (nhãn, không phải logo). */
export function ConDau({ trangThai, className }: { trangThai: keyof typeof DAU; className?: string }) {
  const d = DAU[trangThai];
  return (
    <span className={cn("inline-block -rotate-3 whitespace-nowrap rounded-[3px] border-2 px-2 py-px font-bien text-base font-bold leading-tight", d.lop, className)}>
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
        {mo_ta && <p className="mt-2 text-[15px] text-muc-2">{mo_ta}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

export function Stat({ label, value, hint, icon, tone = "default" }: { label: string; value: string; hint?: string; icon?: ReactNode; tone?: "default" | "warn" | "good" }) {
  return (
    // Không sọc màu bên trái (mẫu "card có sọc" của máy): màu trạng thái nằm ở chính con số
    <div className="min-w-0 border-t border-vach pt-3">
      <p className="flex items-center gap-1.5 text-sm text-muc-2">
        {icon}
        {label}
      </p>
      <p className={cn("mt-0.5 font-bien text-3xl font-semibold leading-tight tabular-nums", tone === "warn" ? "text-dau" : tone === "good" ? "text-xanh" : "")}>
        {value}
      </p>
      {hint && <p className="text-sm text-muc-3">{hint}</p>}
    </div>
  );
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <span className="text-muc-3" aria-hidden="true">
        {icon}
      </span>
      <p className="mt-2 font-medium">{title}</p>
      {children && <div className="mt-1 max-w-sm text-sm text-muc-2">{children}</div>}
    </div>
  );
}

/** Logo: một biển số nhà "Trọ Nhàn" (chữ in hoa hợp lệ: đây là wordmark). */
export function Logo({ className, sang }: { className?: string; sang?: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-[5px] px-2.5 py-1 font-bien text-xl font-bold leading-none tracking-wide",
        sang
          ? "bg-giay text-bien-700 shadow-[inset_0_0_0_2px_var(--color-giay),inset_0_0_0_3.5px_var(--color-bien-700)]"
          : "bg-bien-700 text-tren-bien shadow-[inset_0_0_0_2px_var(--color-bien-700),inset_0_0_0_3.5px_var(--color-tren-bien)]",
        className,
      )}
    >
      TRỌ NHÀN
    </span>
  );
}

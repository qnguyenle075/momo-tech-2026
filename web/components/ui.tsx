// Thành phần giao diện dùng chung: một hệ màu, bo góc, khoảng cách thống nhất.

import type { ReactNode } from "react";

export function cn(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("rounded-2xl bg-white shadow-sm ring-1 ring-stone-900/5", className)}>{children}</div>;
}

const TONE = {
  green: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  amber: "bg-amber-50 text-amber-800 ring-amber-600/20",
  red: "bg-red-50 text-red-700 ring-red-600/20",
  gray: "bg-stone-100 text-stone-600 ring-stone-500/20",
  teal: "bg-teal-50 text-teal-700 ring-teal-600/20",
  sky: "bg-sky-50 text-sky-700 ring-sky-600/20",
} as const;

export function Badge({ tone = "gray", children, className }: { tone?: keyof typeof TONE; children: ReactNode; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset", TONE[tone], className)}>
      {children}
    </span>
  );
}

const BTN = {
  primary: "bg-teal-700 text-white hover:bg-teal-800 shadow-sm",
  secondary: "bg-white text-stone-800 ring-1 ring-inset ring-stone-300 hover:bg-stone-50",
  ghost: "text-stone-600 hover:bg-stone-100",
  dark: "bg-stone-900 text-white hover:bg-stone-800",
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
        "inline-flex items-center justify-center gap-1.5 rounded-xl font-medium transition disabled:cursor-not-allowed disabled:opacity-50",
        size === "sm" && "px-3 py-1.5 text-sm",
        size === "md" && "px-4 py-2 text-sm",
        size === "lg" && "px-6 py-3.5 text-base",
        BTN[variant],
        className,
      )}
    />
  );
}

export function PhongTag({ ma, className }: { ma: string; className?: string }) {
  return (
    <span className={cn("grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-teal-50 text-sm font-semibold text-teal-800 ring-1 ring-inset ring-teal-600/15", className)}>
      {ma}
    </span>
  );
}

export function Stat({ label, value, hint, icon, tone = "default" }: { label: string; value: string; hint?: string; icon: ReactNode; tone?: "default" | "warn" | "good" }) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-2 text-sm text-stone-500">
        <span className={cn("grid h-7 w-7 place-items-center rounded-lg", tone === "warn" ? "bg-amber-50 text-amber-700" : tone === "good" ? "bg-emerald-50 text-emerald-700" : "bg-stone-100 text-stone-600")}>
          {icon}
        </span>
        {label}
      </div>
      <p className="mt-2 text-xl font-semibold tabular-nums tracking-tight">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-stone-500">{hint}</p>}
    </Card>
  );
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <span className="grid h-12 w-12 place-items-center rounded-2xl bg-stone-100 text-stone-500">{icon}</span>
      <p className="mt-3 font-medium">{title}</p>
      {children && <div className="mt-1 max-w-sm text-sm text-stone-500">{children}</div>}
    </div>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2 font-semibold tracking-tight", className)}>
      <span className="grid h-8 w-8 place-items-center rounded-xl bg-gradient-to-br from-teal-600 to-emerald-500 text-white shadow-sm">
        <svg viewBox="0 0 24 24" className="h-4.5 w-4.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M3 10.5 12 3l9 7.5" />
          <path d="M5 9.5V20h14V9.5" />
          <path d="M10 20v-5h4v5" />
        </svg>
      </span>
      Trọ Nhàn
    </span>
  );
}

"use client";

// Ô mật khẩu có nút con mắt để hiện / ẩn chữ đã gõ (đăng nhập, đăng ký, đổi mật khẩu, quên mật khẩu).

import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { cn } from "./ui";

export default function OMatKhau({
  value,
  onChange,
  placeholder,
  autoComplete,
  className,
  loi = false,
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
  autoComplete: "current-password" | "new-password";
  /** Lớp của ô nhập (cỡ chữ, chiều cao) theo form chứa nó */
  className: string;
  loi?: boolean;
}) {
  const [hien, setHien] = useState(false);
  return (
    <div className="relative">
      <input
        className={cn(className, "pr-12", loi && "!border-dau")}
        aria-label={placeholder}
        aria-invalid={loi || undefined}
        placeholder={placeholder}
        type={hien ? "text" : "password"}
        autoComplete={autoComplete}
        autoCapitalize="none"
        spellCheck={false}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <button
        type="button"
        onClick={() => setHien((h) => !h)}
        aria-label={hien ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
        aria-pressed={hien}
        title={hien ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
        className="absolute right-1.5 top-1/2 grid h-9 w-9 -translate-y-1/2 place-items-center rounded-md text-muc-3 hover:bg-mat-2 hover:text-muc"
      >
        {hien ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
      </button>
    </div>
  );
}

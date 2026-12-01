"use client";

// Thông tin chủ trọ in lên hợp đồng (Bên cho thuê). Chủ trọ tự nhập; lưu trong hồ sơ nhà trọ, KHÔNG đưa cho AI.

import { LoaderCircle } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import type { ChuTro } from "@/lib/types";
import { Button } from "./ui";

const TRUONG: [keyof ChuTro, string, string][] = [
  ["ho_ten", "Họ và tên", "Nguyễn Văn A"],
  ["ngay_sinh", "Ngày sinh", "01/01/1980"],
  ["cccd", "Số CCCD", "12 chữ số"],
  ["ngay_cap", "Ngày cấp", "01/01/2021"],
  ["noi_cap", "Nơi cấp", "Cục Cảnh sát QLHC về TTXH"],
  ["dia_chi", "Địa chỉ thường trú", ""],
  ["sdt", "Số điện thoại", ""],
  ["dia_chi_nha_tro", "Địa chỉ nhà trọ", "Số nhà, đường, phường, quận, tỉnh"],
];

export default function FormChuTro({ dau, onXong }: { dau?: Partial<ChuTro> | null; onXong: () => Promise<void> }) {
  const [v, setV] = useState<Partial<ChuTro>>(dau || {});
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");
  const [xong, setXong] = useState(false);
  const o = "min-h-11 w-full rounded-[8px] border border-vach-dam bg-cotton px-3 text-[15px] text-in placeholder:text-muc-3";

  async function luu(e: React.FormEvent) {
    e.preventDefault();
    setDang(true);
    setLoi("");
    setXong(false);
    try {
      await api("/api/chu-tro", { body: v });
      await onXong();
      setXong(true);
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <form onSubmit={luu}>
      <p className="mb-4 text-[15px] text-muc-2">
        In lên phần Bên cho thuê của hợp đồng. Chỉ anh/chị thấy; trợ lý AI không đọc được thông tin này. Để trống mục nào thì bản in
        có dòng chấm để ghi tay.
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        {TRUONG.map(([k, nhan, goiY]) => (
          <label key={k} className={k === "dia_chi" || k === "dia_chi_nha_tro" ? "sm:col-span-2" : ""}>
            <span className="mb-1 block text-sm text-muc-2">{nhan}</span>
            <input
              className={o}
              value={v[k] ?? ""}
              placeholder={goiY}
              inputMode={k === "cccd" || k === "sdt" ? "numeric" : undefined}
              onChange={(e) => setV((x) => ({ ...x, [k]: e.target.value }))}
            />
          </label>
        ))}
      </div>
      <div className="mt-4 flex items-center gap-3">
        <Button type="submit" disabled={dang}>
          {dang && <LoaderCircle className="h-4 w-4 animate-spin" />} Lưu thông tin
        </Button>
        {xong && <span className="text-[15px] text-muc-2">Đã lưu</span>}
      </div>
      {loi && (
        <p className="mt-2 text-sm text-dau" role="alert">
          {loi}
        </p>
      )}
    </form>
  );
}

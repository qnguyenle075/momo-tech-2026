"use client";

import Link from "next/link";
import { TienVeTab } from "@/components/tabs/TienVeTab";
import { TieuDe } from "@/components/ui";
import { useNhaTro } from "@/lib/nha-tro";

export default function TienVe() {
  const { state, taiLai } = useNhaTro();
  return (
    <>
      <TieuDe ten="Tiền về" mo_ta="Chuyển khoản vào tài khoản nhận tiền. Có mã hóa đơn trong nội dung thì tự khớp." />
      {!state.nha_tro.ngan_hang && (
        <p className="mb-4 rounded-md border-l-4 border-dau bg-dau-nen px-3 py-2 text-[15px]">
          Chưa cài tài khoản nhận tiền.{" "}
          <Link href="/app/cai-dat" className="font-medium text-bien-700 underline">
            Cài ngay
          </Link>
        </p>
      )}
      <TienVeTab state={state} onXong={taiLai} />
    </>
  );
}

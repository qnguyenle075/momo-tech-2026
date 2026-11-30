"use client";

import { ClipboardCheck } from "lucide-react";
import Link from "next/link";
import NhapPanel from "@/components/NhapPanel";
import { Empty, TieuDe } from "@/components/ui";
import { useNhaTro } from "@/lib/nha-tro";

export default function Duyet() {
  const { state, taiLai } = useNhaTro();
  return (
    <>
      <TieuDe ten="Chờ duyệt" mo_ta="Trợ lý chỉ soạn sẵn. Không có gì thay đổi cho tới khi bạn bấm Duyệt." />
      {state.ban_nhap.length === 0 ? (
        <Empty icon={<ClipboardCheck className="h-6 w-6" />} title="Không có gì cần duyệt">
          Chụp công tơ ở{" "}
          <Link href="/app/chot-so" className="font-medium text-bien-700 underline">
            Chốt số
          </Link>{" "}
          hoặc nhắn{" "}
          <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
            Trợ lý
          </Link>
          , bản nháp sẽ hiện ở đây.
        </Empty>
      ) : (
        <NhapPanel nhaps={state.ban_nhap} onXong={taiLai} />
      )}
    </>
  );
}

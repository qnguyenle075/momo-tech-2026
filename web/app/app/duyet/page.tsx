"use client";

import { ClipboardCheck } from "lucide-react";
import Link from "next/link";
import NhapPanel from "@/components/NhapPanel";
import { Empty, TieuDe } from "@/components/ui";
import { useNhaTro } from "@/lib/nha-tro";

export default function Duyet() {
  const { state, taiLai } = useNhaTro();
  return (
    <div className="flex flex-1 flex-col">
      <TieuDe ten="Chờ duyệt" mo_ta="Trợ lý chỉ soạn sẵn. Không có gì thay đổi cho tới khi bạn bấm Duyệt." />
      <NhapPanel nhaps={state.ban_nhap} onXong={taiLai} />
      {state.ban_nhap.length === 0 && (
        <div className="giay-cotton-phang grid flex-1 place-items-center">
          <Empty icon={<ClipboardCheck className="h-10 w-10" />} title="Không có gì cần duyệt">
            Gửi ảnh công tơ hoặc nhắn{" "}
            <Link href="/app/tro-ly" className="font-medium text-muc underline">
              Trợ lý
            </Link>
            , bản nháp sẽ hiện ở đây.
          </Empty>
        </div>
      )}
    </div>
  );
}

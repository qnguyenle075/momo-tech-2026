"use client";

import { useRouter } from "next/navigation";
import ChatPanel from "@/components/ChatPanel";
import { tongHop, useNhaTro } from "@/lib/nha-tro";

export default function TroLy() {
  const { state, taiLai } = useNhaTro();
  const router = useRouter();
  return <ChatPanel state={state} onXong={taiLai} soNhap={tongHop(state).soNhap} moDuyet={() => router.push("/app/duyet")} />;
}

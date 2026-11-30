import { Suspense, type ReactNode } from "react";
import AppShell from "@/components/AppShell";

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<div className="p-10 text-center text-stone-600">Đang mở sổ nhà trọ…</div>}>
      <AppShell>{children}</AppShell>
    </Suspense>
  );
}

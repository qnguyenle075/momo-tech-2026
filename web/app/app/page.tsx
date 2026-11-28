import { Suspense } from "react";
import Dashboard from "@/components/Dashboard";

export default function Page() {
  return (
    <Suspense fallback={<div className="p-10 text-center text-stone-500">Đang tải…</div>}>
      <Dashboard />
    </Suspense>
  );
}

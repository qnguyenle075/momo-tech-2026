import { Suspense } from "react";
import TrangNguoiThue from "@/components/TrangNguoiThue";

export default function Page() {
  return (
    <Suspense fallback={<div className="p-10 text-center text-muc-3">Đang tải hóa đơn…</div>}>
      <TrangNguoiThue />
    </Suspense>
  );
}

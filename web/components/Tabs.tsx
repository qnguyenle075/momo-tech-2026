"use client";

import { useMemo, useState } from "react";
import { api, tenKy, vnd, type State } from "@/lib/api";

const TRANG_THAI = {
  da_thu: { ten: "Đã thu", cls: "bg-emerald-100 text-emerald-800" },
  thu_mot_phan: { ten: "Thu một phần", cls: "bg-amber-100 text-amber-800" },
  chua_thu: { ten: "Chưa thu", cls: "bg-stone-200 text-stone-700" },
} as const;

function Badge({ cls, children }: { cls: string; children: React.ReactNode }) {
  return <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}>{children}</span>;
}

export function HoaDonTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const kys = useMemo(() => [...new Set(state.hoa_don.map((h) => h.ky))].sort().reverse(), [state.hoa_don]);
  const [ky, setKy] = useState(kys[0] || "");
  const [mo, setMo] = useState<string | null>(null);
  const [daChep, setDaChep] = useState("");
  const ds = state.hoa_don.filter((h) => h.ky === (ky || kys[0]));

  if (kys.length === 0) return <p className="p-4 text-stone-500">Chưa có hóa đơn. Nhắn “lập hóa đơn tháng này”.</p>;

  const tong = ds.reduce((s, h) => s + h.tong, 0);
  const daThu = ds.reduce((s, h) => s + h.da_thu, 0);

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        {kys.map((k) => (
          <button
            key={k}
            onClick={() => setKy(k)}
            className={`rounded-lg px-3 py-1 text-sm ${(ky || kys[0]) === k ? "bg-stone-900 text-white" : "bg-stone-100"}`}
          >
            {tenKy(k)}
          </button>
        ))}
        <span className="ml-auto text-sm text-stone-600">
          Đã thu <b>{vnd(daThu)}</b> / {vnd(tong)}
        </span>
      </div>
      <ul className="divide-y divide-stone-100">
        {ds.map((h) => (
          <li key={h.ma_hd} className="py-2">
            <button className="flex w-full items-center gap-3 text-left" onClick={() => setMo(mo === h.ma_hd ? null : h.ma_hd)}>
              <span className="w-10 font-semibold">{h.phong}</span>
              <span className="flex-1 truncate text-stone-600">{h.ten_nguoi_thue}</span>
              <span className="font-medium">{vnd(h.tong)}</span>
              <Badge cls={TRANG_THAI[h.trang_thai].cls}>{TRANG_THAI[h.trang_thai].ten}</Badge>
            </button>
            {mo === h.ma_hd && (
              <div className="mt-2 rounded-xl bg-stone-50 p-3 text-sm">
                <table className="w-full">
                  <tbody>
                    {h.dong.map((d) => (
                      <tr key={d.ma}>
                        <td className="py-0.5 text-stone-600">{d.mo_ta}</td>
                        <td className="py-0.5 text-right">{vnd(d.thanh_tien)}</td>
                      </tr>
                    ))}
                    <tr className="border-t border-stone-200 font-semibold">
                      <td className="pt-1">Tổng</td>
                      <td className="pt-1 text-right">{vnd(h.tong)}</td>
                    </tr>
                    {h.da_thu > 0 && (
                      <tr>
                        <td className="text-stone-600">Đã thu</td>
                        <td className="text-right">{vnd(h.da_thu)}</td>
                      </tr>
                    )}
                  </tbody>
                </table>
                <p className="mt-2 text-xs text-stone-500">Mã chuyển khoản: {h.ma_hd}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <button
                    className="rounded-lg bg-teal-700 px-3 py-1.5 text-white"
                    onClick={async () => {
                      await navigator.clipboard.writeText(state.link_hoa_don_goc + h.token);
                      setDaChep(h.ma_hd);
                    }}
                  >
                    {daChep === h.ma_hd ? "Đã chép link ✓" : "Chép link gửi người thuê"}
                  </button>
                  <a className="rounded-lg border border-stone-300 px-3 py-1.5" href={`/hoa-don?t=${h.token}`} target="_blank">
                    Xem trang người thuê
                  </a>
                  {h.trang_thai !== "da_thu" && (
                    <button
                      className="rounded-lg border border-stone-300 px-3 py-1.5"
                      onClick={async () => {
                        if (!confirm(`Xác nhận đã nhận tiền mặt ${vnd(h.tong - h.da_thu)} của ${h.phong}?`)) return;
                        await api(`/api/hoa-don/${h.ma_hd}/thu`, { body: { so_tien: h.tong - h.da_thu } });
                        await onXong();
                      }}
                    >
                      Đã thu tiền mặt
                    </button>
                  )}
                </div>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function PhongTab({ state }: { state: State }) {
  if (state.phong.length === 0)
    return (
      <p className="p-4 text-stone-500">
        Chưa có phòng. Nhắn ví dụ: “Nhà tôi có 8 phòng, 2tr5 một tháng, điện 3k5, nước 100k một người, wifi 50k”.
      </p>
    );
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-left text-stone-500">
          <tr>
            <th className="py-1">Phòng</th>
            <th>Người thuê</th>
            <th className="text-center">Số người</th>
            <th className="text-right">Điện kỳ trước → kỳ này</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-stone-100">
          {state.phong.map((p) => (
            <tr key={p.ma}>
              <td className="py-2 font-semibold">{p.ma}</td>
              <td>{p.ten_nguoi_thue || <span className="text-stone-400">trống</span>}</td>
              <td className="text-center">{p.so_nguoi}</td>
              <td className="text-right">
                {p.chi_so_truoc.dien} →{" "}
                {p.chi_so.dien != null ? (
                  <b>
                    {p.chi_so.dien} <span className="font-normal text-stone-500">(+{p.chi_so.dien - p.chi_so_truoc.dien})</span>
                  </b>
                ) : (
                  <span className="text-amber-700">chưa chốt</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function TienVeTab({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const [dang, setDang] = useState("");
  const [loi, setLoi] = useState("");

  async function giaLap(kieu: string) {
    setDang(kieu);
    setLoi("");
    try {
      await api("/api/demo/tien-ve", { body: { kieu } });
      await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang("");
    }
  }

  return (
    <div>
      {state.nha_tro.demo && (
        <div className="mb-3 rounded-xl bg-sky-50 p-3 text-sm">
          <p className="font-medium text-sky-900">Giả lập tiền về (thay cho chuyển khoản thật qua SePay)</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {[
              ["dung_ma", "Chuyển đúng mã hóa đơn"],
              ["lon_xon", "Nội dung lộn xộn (AI khớp)"],
              ["thieu", "Chuyển thiếu tiền"],
            ].map(([k, ten]) => (
              <button
                key={k}
                onClick={() => giaLap(k)}
                disabled={!!dang}
                className="rounded-lg bg-sky-700 px-3 py-1.5 text-white disabled:opacity-50"
              >
                {dang === k ? "…" : ten}
              </button>
            ))}
          </div>
          {loi && <p className="mt-2 text-red-600">{loi}</p>}
        </div>
      )}
      {state.giao_dich.length === 0 ? (
        <p className="p-4 text-stone-500">Chưa có giao dịch nào.</p>
      ) : (
        <ul className="divide-y divide-stone-100 text-sm">
          {state.giao_dich.map((g) => (
            <li key={g.id} className="flex items-start gap-3 py-2">
              <div className="flex-1 min-w-0">
                <p className="font-medium">{vnd(g.so_tien)}</p>
                <p className="truncate text-stone-600">“{g.noi_dung}”</p>
                <p className="text-xs text-stone-400">
                  {g.thoi_gian} · {g.nguon === "sepay" ? "SePay" : g.nguon === "gia_lap" ? "giả lập" : g.nguon}
                  {g.ghi_chu && <span className="text-amber-700"> · {g.ghi_chu}</span>}
                </p>
              </div>
              {g.trang_thai === "da_khop" ? (
                <Badge cls="bg-emerald-100 text-emerald-800">Đã khớp {g.hoa_don.join(", ")}</Badge>
              ) : (
                <Badge cls="bg-amber-100 text-amber-800">Chưa khớp</Badge>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const KQ_BL = {
  khop: { ten: "Khớp tiền về thật", cls: "bg-emerald-100 text-emerald-800" },
  chua_thay_tien_ve: { ten: "⚠️ Chưa thấy tiền về — nghi biên lai giả", cls: "bg-red-100 text-red-800" },
  khong_doc_duoc: { ten: "Không đọc được", cls: "bg-stone-200 text-stone-700" },
} as const;

export function BienLaiTab({ state }: { state: State }) {
  if (state.bien_lai.length === 0)
    return <p className="p-4 text-stone-500">Người thuê gửi biên lai qua link hóa đơn sẽ hiện ở đây.</p>;
  return (
    <ul className="divide-y divide-stone-100 text-sm">
      {state.bien_lai.map((b) => (
        <li key={b.id} className="flex items-start gap-3 py-2">
          <div className="flex-1">
            <p className="font-medium">
              {b.phong} · {tenKy(b.ky)}
            </p>
            <p className="text-stone-600">
              Biên lai ghi: {typeof b.doc_duoc.so_tien === "number" ? vnd(b.doc_duoc.so_tien) : "?"}
              {b.doc_duoc.ngan_hang ? ` · ${String(b.doc_duoc.ngan_hang)}` : ""}
            </p>
            {b.doc_duoc.dau_hieu_bat_thuong ? (
              <p className="text-xs text-red-700">AI nhận xét: {String(b.doc_duoc.dau_hieu_bat_thuong)}</p>
            ) : null}
          </div>
          <Badge cls={KQ_BL[b.ket_qua].cls}>{KQ_BL[b.ket_qua].ten}</Badge>
        </li>
      ))}
    </ul>
  );
}

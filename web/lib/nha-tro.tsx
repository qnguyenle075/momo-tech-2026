"use client";

// Dữ liệu nhà trọ dùng chung cho mọi trang /app/*: tải /api/state một lần, trang nào cũng gọi taiLai() sau khi thay đổi.

import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { ApiLoi, api, token } from "./api";
import type { LoaiChiSo, State } from "./types";

type NhaTroCtx = { state: State; taiLai: () => Promise<void>; thoat: () => void };

const Ctx = createContext<NhaTroCtx | null>(null);

export function useNhaTro(): NhaTroCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error("useNhaTro phải nằm trong NhaTroProvider");
  return v;
}

/** Các loại chỉ số phải chốt mỗi tháng: luôn có điện; có nước nếu nước tính theo khối (đồng hồ nước). */
export function loaiCanChot(s: State): LoaiChiSo[] {
  return (s.nha_tro.bang_gia as { cach_tinh_nuoc?: string } | null)?.cach_tinh_nuoc === "theo_khoi" ? ["dien", "nuoc"] : ["dien"];
}

/** Phòng đã chốt đủ mọi chỉ số cần chốt của kỳ này. */
export function daChotDu(s: State, p: State["phong"][number]) {
  return loaiCanChot(s).every((l) => p.chi_so[l] != null);
}

/** Hóa đơn của phòng trong KỲ ĐANG THU (nếu đã lập). */
export function hoaDonKyNay(s: State, ma: string) {
  return s.hoa_don.find((h) => h.ky === s.ky_hien_tai && h.phong === ma && !h.rieng && !h.nguoi_cu);
}

/** Số liệu tổng hợp dùng ở Tổng quan, thanh điều hướng. */
export function tongHop(s: State) {
  // "Đã thu" luôn tính cho KỲ ĐANG THU (khớp tiêu đề "Kỳ thu tháng N"); trước đây lấy kỳ của hóa đơn mới nhất
  const kyMoi = s.ky_hien_tai;
  const hdKy = s.hoa_don.filter((h) => h.ky === kyMoi);
  const no = s.hoa_don.filter((h) => h.tong > h.da_thu);
  return {
    kyMoi,
    phaiThu: hdKy.reduce((t, h) => t + h.tong, 0),
    daThu: hdKy.reduce((t, h) => t + h.da_thu, 0),
    conNo: no.reduce((t, h) => t + h.tong - h.da_thu, 0),
    phongNo: new Set(no.map((h) => h.phong)).size,
    chuaChot: s.phong.filter((p) => p.ten_nguoi_thue && !daChotDu(s, p) && !hoaDonKyNay(s, p.ma)).length,
    daChot: s.phong.filter((p) => p.ten_nguoi_thue && (daChotDu(s, p) || hoaDonKyNay(s, p.ma))).length,
    // chốt đủ số nhưng chưa lập hóa đơn kỳ đang thu
    choLap: s.phong.filter((p) => p.ten_nguoi_thue && daChotDu(s, p) && !hoaDonKyNay(s, p.ma)).length,
    // Cùng mẫu số với dangO: phòng ĐANG Ở đã có hóa đơn kỳ này. Trước đây đếm mọi hóa đơn của kỳ, nên phòng lập hóa đơn
    // rồi trả phòng vẫn bị đếm → "3/2". Hóa đơn của người đã dọn đi vẫn tính trong tiền phải thu / còn nợ.
    daLap: s.phong.filter((p) => p.ten_nguoi_thue && hoaDonKyNay(s, p.ma)).length,
    dangO: s.phong.filter((p) => p.ten_nguoi_thue).length,
    soNhap: s.ban_nhap.length,
    gdChuaKhop: s.giao_dich.filter((g) => g.trang_thai === "chua_khop").length,
  };
}

export function NhaTroProvider({ children, choTai }: { children: ReactNode; choTai: (loi: string) => ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<State | null>(null);
  const [loi, setLoi] = useState("");

  const thoat = useCallback(() => {
    token.xoa();
    router.replace("/dang-nhap");
  }, [router]);

  const xuLyLoi = useCallback(
    (e: unknown) => {
      if (e instanceof ApiLoi && e.status === 401) return thoat();
      setLoi((e as Error).message);
    },
    [thoat],
  );

  const taiLai = useCallback(
    () =>
      api<State>("/api/state")
        .then((s) => {
          setState(s);
          setLoi("");
        })
        .catch(xuLyLoi),
    [xuLyLoi],
  );

  useEffect(() => {
    if (!token.get()) {
      router.replace("/dang-nhap");
      return;
    }
    let huy = false;
    api<State>("/api/state")
      .then((s) => !huy && setState(s))
      .catch((e) => !huy && xuLyLoi(e));
    return () => {
      huy = true;
    };
  }, [router, xuLyLoi]);

  useEffect(() => {
    const lai = () => {
      if (document.visibilityState === "visible" && token.get()) void taiLai();
    };
    document.addEventListener("visibilitychange", lai);
    window.addEventListener("focus", lai);
    return () => {
      document.removeEventListener("visibilitychange", lai);
      window.removeEventListener("focus", lai);
    };
  }, [taiLai]);

  const giaTri = useMemo(() => (state ? { state, taiLai, thoat } : null), [state, taiLai, thoat]);
  if (!giaTri) return <>{choTai(loi)}</>;
  return <Ctx.Provider value={giaTri}>{children}</Ctx.Provider>;
}

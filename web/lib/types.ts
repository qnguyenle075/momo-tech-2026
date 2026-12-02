// Kiểu dữ liệu trả về từ API (khớp với backend/app).

export type CanhBao = { ma: string; muc: "loi" | "canh_bao"; thong_diep: string };
export type BanNhap = {
  id: string;
  loai: string;
  payload: Record<string, unknown>;
  mo_ta: string;
  canh_bao: CanhBao[];
  tao_luc: string;
  /** bản nháp nối tiếp: các bản được duyệt kèm khi duyệt bản này */
  phu_thuoc?: string[];
};
export type DongTien = { ma: string; mo_ta: string; so_luong: number; don_gia: number; thanh_tien: number };
export type HoaDon = {
  ma_hd: string;
  token: string;
  ky: string;
  phong: string;
  ten_nguoi_thue: string | null;
  dong: DongTien[];
  tong: number;
  da_thu: number;
  trang_thai: "chua_thu" | "thu_mot_phan" | "da_thu";
  /** Hóa đơn riêng một khoản (tiền cọc, phí thu riêng…), không phải hóa đơn tháng. */
  rieng?: boolean;
  mo_ta?: string | null;
  /** hóa đơn của người thuê đã trả phòng (chốt lại, vẫn thu tiếp nếu còn nợ) */
  nguoi_cu?: boolean;
  /** người thuê đã gửi biên lai, chờ chủ trọ duyệt */
  bien_lai_cho?: { nhap_id: string; luc: string } | null;
  /** mọi biên lai người thuê đã gửi cho hóa đơn này (ảnh trên S3) */
  bien_lai_ds?: { key: string; luc: string; so_tien_doc: number | null }[];
};
export type Phong = {
  ma: string;
  so_nguoi: number;
  ten_nguoi_thue: string | null;
  sdt: string | null;
  gia_phong: number | null;
  /** Số lượng cho phí tính theo số lượng (vd {"Gửi xe": 2}); thiếu = chưa khai, đang tính 0. */
  so_luong_phi?: Record<string, number>;
  chi_so: { dien: number | null; nuoc: number | null };
  /** Mốc kỳ trước (hoặc chỉ số đầu). null = phòng chưa có chỉ số đầu, KHÔNG phải 0. */
  chi_so_truoc: { dien: number | null; nuoc: number | null };
  /** Hóa đơn kỳ hiện tại nếu lập ngay bây giờ (đủ các khoản), hoặc lý do chưa tính được. */
  du_kien?: { tinh_duoc: boolean; tong?: number; dong?: { mo_ta: string; thanh_tien: number }[]; ly_do?: string };
};
export type LoaiChiSo = "dien" | "nuoc";
export type GiaoDich = {
  id: string;
  nguon: string;
  so_tien: number;
  noi_dung: string;
  thoi_gian: string;
  trang_thai: "da_khop" | "chua_khop" | "bo_qua";
  ghi_chu: string;
  hoa_don: string[];
  khop_boi?: "ma_hoa_don" | "chu_tro";
  phan_bo?: { ma_hd: string; so_tien: number }[];
};
export type TinNhan = {
  role: "user" | "assistant";
  text: string;
  /** mã hóa đơn cần hiện VietQR */
  qr?: string[];
  /** khóa S3 của ảnh chủ trọ gửi kèm (lịch sử) */
  anh?: string[];
  /** mã bản nháp hợp đồng trợ lý soạn ở lượt đó (thẻ "Xem hợp đồng") */
  hop_dong?: string[];
  /** bản nháp trợ lý soạn ở lượt đó và trạng thái hiện tại (duyệt ngay trong chat) */
  nhap?: NhapTrongTin[];
};
export type Phien = { id: string; tieu_de: string; cap_nhat_luc: string; so_tin: number };
export type NganHang = { bin: string; ten_ngan_hang: string; so_tk: string; ten_tk: string };
/** Thông tin chủ trọ in lên hợp đồng (chủ trọ tự nhập ở Cài đặt; không đưa cho AI). */
export type ChuTro = {
  ho_ten: string;
  ngay_sinh: string;
  cccd: string;
  ngay_cap: string;
  noi_cap: string;
  dia_chi: string;
  sdt: string;
  dia_chi_nha_tro: string;
};
export type HopDong = {
  id: string;
  tao_luc: string;
  nha_tro: string | null;
  chu_tro: Partial<ChuTro>;
  ma: string;
  ten_nguoi_thue: string;
  sdt_nguoi_thue: string | null;
  so_nguoi: number;
  ngay_bat_dau: string;
  ngay_ket_thuc: string;
  thoi_han_thang: number;
  tien_coc: number;
  ngay_thu_tien: number;
  gia_phong: number;
  bang_gia: Record<string, unknown>;
  so_luong_phi: Record<string, number>;
};
export type State = {
  ky_hien_tai: string;
  nha_tro: {
    ten: string;
    thu_nghiem: boolean;
    kich_ban: string | null;
    ngan_hang: NganHang | null;
    bang_gia: Record<string, unknown> | null;
    chu_tro?: Partial<ChuTro> | null;
    /** tên đăng nhập (tài khoản tạo trước 02/12 thì chưa có, form đổi mật khẩu cho nhập tay) */
    ten_dang_nhap?: string | null;
  };
  hop_dong?: HopDong[];
  phong: Phong[];
  ban_nhap: BanNhap[];
  hoa_don: HoaDon[];
  giao_dich: GiaoDich[];
  link_hoa_don_goc: string;
  ds_ngan_hang: { bin: string; ten: string }[];
};
export type ChatKetQua = {
  tra_loi: string;
  ban_nhap: BanNhap[];
  tool: string[];
  qr?: string[];
  /** Mã cuộc trò chuyện (phiên) chứa tin vừa gửi */
  phien?: string;
  anh: Record<
    string,
    { loai?: string; chi_so?: number | null; so_tien?: number | null; do_tin_cay?: number; can_chup_lai?: boolean; goi_y?: number[]; anh_cat_key?: string }
  >;
};

export type NhapTrongTin = { id: string; mo_ta: string; loai: string; trang_thai?: "cho" | "da_duyet" | "da_bo" };

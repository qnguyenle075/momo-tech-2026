import BatDau from "@/components/BatDau";

const BUOC = [
  { so: "1", tieu_de: "Chụp đồng hồ, nói phòng nào", mo_ta: "Gửi ảnh kèm câu “phòng 3”. AI đọc chỉ số, phát hiện số bất thường và hỏi lại khi ảnh mờ." },
  { so: "2", tieu_de: "Nhắn như nhắn tin", mo_ta: "“Phòng 3 thêm 1 người, trừ 200k sửa vòi”. AI hiểu và soạn sẵn, bạn chỉ bấm Duyệt." },
  { so: "3", tieu_de: "Gửi link có mã QR", mo_ta: "Mỗi hóa đơn có link riêng và mã VietQR điền sẵn số tiền, nội dung chuyển khoản." },
  { so: "4", tieu_de: "Tiền về tự khớp", mo_ta: "Tiền về là hóa đơn tự chuyển “Đã thu”. Nội dung lộn xộn thì AI đoán giúp; biên lai không có tiền về thật sẽ bị cảnh báo." },
];

export default function Home() {
  return (
    <main className="flex-1">
      <section className="mx-auto max-w-5xl px-5 pt-14 pb-10">
        <p className="text-sm font-semibold text-teal-700">Trợ lý AI cho chủ phòng trọ</p>
        <h1 className="mt-2 text-3xl sm:text-5xl font-bold leading-tight">
          Cuối tháng tính tiền trọ
          <br />
          <span className="text-teal-700">không cần nhập liệu.</span>
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-stone-600">
          Chụp ảnh đồng hồ điện nước, nhắn một câu tiếng Việt. AI lập hóa đơn, gửi mã QR cho người thuê và đối soát tiền về.
          Mọi thay đổi đều chờ bạn bấm duyệt.
        </p>
        <div className="mt-8">
          <BatDau />
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-5 pb-16 grid gap-4 sm:grid-cols-2">
        {BUOC.map((b) => (
          <div key={b.so} className="rounded-2xl border border-stone-200 bg-white p-5">
            <div className="flex items-center gap-3">
              <span className="grid h-8 w-8 place-items-center rounded-full bg-teal-700 text-white text-sm font-bold">{b.so}</span>
              <h2 className="font-semibold">{b.tieu_de}</h2>
            </div>
            <p className="mt-2 text-stone-600">{b.mo_ta}</p>
          </div>
        ))}
      </section>

      <footer className="border-t border-stone-200 py-6 text-center text-sm text-stone-500">
        Bài dự thi MoMo Tech Contest 2026 · Dữ liệu demo hoàn toàn là dữ liệu giả · AI: Amazon Nova trên Amazon Bedrock
      </footer>
    </main>
  );
}

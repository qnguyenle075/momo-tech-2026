import Link from "next/link";
import BatDau from "@/components/BatDau";
import { Logo } from "@/components/ui";

// Đăng nhập: tấm mực bên trái (câu hứa và 3 việc trợ lý làm), mặt bàn nỉ bên phải với form rộng.
const VIEC = [
  ["Chụp công tơ, nhắn tên phòng", "Trợ lý đọc số và soạn sẵn chỉ số kỳ này."],
  ["Bấm Duyệt", "Không có gì thay đổi cho tới khi bạn đồng ý."],
  ["Gửi link cho người thuê", "Hóa đơn kèm mã VietQR đúng số tiền."],
];

export default function DangNhap() {
  return (
    <main className="grid flex-1 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <section className="hidden flex-col justify-between bg-bang px-12 py-12 text-chu-bang lg:flex xl:px-16">
        <Link href="/">
          <Logo sang className="text-3xl" />
        </Link>
        <div>
          <p className="max-w-[16ch] font-bien text-6xl leading-[1.04]">Sổ thu tiền trọ của bạn, có người ghi hộ.</p>
          <ol className="mt-12 max-w-lg border-t border-chu-bang/25">
            {VIEC.map(([viec, mo_ta], i) => (
              <li key={viec} className="grid grid-cols-[2.25rem_minmax(0,1fr)] border-b border-chu-bang/25 py-4">
                <span className="font-bien text-xl">{i + 1}</span>
                <span>
                  <span className="block text-lg font-semibold">{viec}</span>
                  <span className="text-base text-chu-bang/75">{mo_ta}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>
        <p className="text-sm text-chu-bang/70">Bài dự thi MoMo Tech Contest 2026</p>
      </section>
      <section className="ban flex flex-col px-5 py-8 sm:px-12">
        <Link href="/" className="lg:hidden">
          <Logo className="text-2xl" />
        </Link>
        <div className="mx-auto my-auto w-full max-w-[36rem] py-10">
          <h1 className="font-bien text-5xl sm:text-6xl">Vào sổ nhà trọ</h1>
          <p className="mb-8 mt-3 text-lg text-muc-2">Ban giám khảo dùng tài khoản thử nghiệm được ghi trong tài liệu hướng dẫn.</p>
          <BatDau />
        </div>
      </section>
    </main>
  );
}

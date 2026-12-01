import Link from "next/link";
import BatDau from "@/components/BatDau";
import { Logo } from "@/components/ui";

export default function DangNhap() {
  return (
    <main className="grid flex-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <section className="hidden flex-col justify-between bg-bien-700 p-10 text-tren-bien lg:flex">
        <Link href="/">
          <Logo sang />
        </Link>
        <p className="max-w-md font-bien text-5xl font-semibold leading-[1.05]">Sổ thu tiền trọ của bạn, có người ghi hộ.</p>
        <p className="text-sm text-bien-100">Bài dự thi MoMo Tech Contest 2026</p>
      </section>
      <section className="flex flex-col px-5 py-8 sm:px-10">
        <Link href="/" className="lg:hidden">
          <Logo />
        </Link>
        <div className="my-auto w-full max-w-md py-10">
          <h1 className="font-bien text-4xl font-semibold">Đăng nhập</h1>
          <p className="mb-6 mt-2 text-muc-2">Ban giám khảo dùng tài khoản thử nghiệm được ghi trong tài liệu hướng dẫn.</p>
          <BatDau />
        </div>
      </section>
    </main>
  );
}

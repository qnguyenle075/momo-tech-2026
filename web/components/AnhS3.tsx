"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { cn } from "./ui";

/** Ảnh riêng tư trên S3: lấy link xem tạm thời (presigned) rồi hiển thị. */
export default function AnhS3({ s3Key, alt, className, onClick }: { s3Key: string; alt: string; className?: string; onClick?: (url: string) => void }) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    let huy = false;
    api<{ url: string }>(`/api/anh?key=${encodeURIComponent(s3Key)}`)
      .then((r) => !huy && setUrl(r.url))
      .catch(() => {});
    return () => {
      huy = true;
    };
  }, [s3Key]);
  if (!url) return <div className={cn("animate-pulse rounded-lg bg-stone-100", className)} />;
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={url} alt={alt} className={cn("cursor-zoom-in rounded-lg object-cover", className)} onClick={() => onClick?.(url)} />
  );
}

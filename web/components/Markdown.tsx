// Hiển thị markdown đơn giản từ Nova (**đậm**, danh sách, [link](url), ---) mà không dùng innerHTML.

import type { ReactNode } from "react";

function inline(text: string, key: string): ReactNode[] {
  const out: ReactNode[] = [];
  const re = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s)]+)|_(.+?)_/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const k = `${key}-${i++}`;
    if (m[1]) out.push(<strong key={k} className="font-semibold">{m[1]}</strong>);
    else if (m[2])
      out.push(
        <a key={k} href={m[3]} target="_blank" rel="noreferrer" className="font-medium text-bien-700 underline underline-offset-2">
          {m[2]}
        </a>,
      );
    else if (m[4])
      out.push(
        <a key={k} href={m[4]} target="_blank" rel="noreferrer" className="break-all font-medium text-bien-700 underline underline-offset-2">
          {m[4]}
        </a>,
      );
    else if (m[5]) out.push(<em key={k}>{m[5]}</em>);
    last = re.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export default function Markdown({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;
  const flush = () => {
    if (!list) return;
    const L = list.ordered ? "ol" : "ul";
    blocks.push(
      <L key={`l${blocks.length}`} className={list.ordered ? "list-decimal space-y-0.5 pl-5" : "list-disc space-y-0.5 pl-5"}>
        {list.items.map((it, i) => (
          <li key={i}>{inline(it, `li${blocks.length}-${i}`)}</li>
        ))}
      </L>,
    );
    list = null;
  };

  text.split("\n").forEach((raw, idx) => {
    const line = raw.trimEnd();
    const ul = line.match(/^\s*[-*•]\s+(.*)$/);
    const ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (ul || ol) {
      const ordered = !!ol;
      if (!list || list.ordered !== ordered) {
        flush();
        list = { ordered, items: [] };
      }
      list.items.push((ul || ol)![1]);
      return;
    }
    flush();
    if (/^\s*-{3,}\s*$/.test(line)) blocks.push(<hr key={`h${idx}`} className="my-2 border-vach" />);
    else if (/^\s*>\s?/.test(line))
      blocks.push(
        <p key={`q${idx}`} className="border-l-2 border-vang-vien pl-2 text-muc-2">
          {inline(line.replace(/^\s*>\s?/, ""), `q${idx}`)}
        </p>,
      );
    else if (line.trim()) blocks.push(<p key={`p${idx}`}>{inline(line, `p${idx}`)}</p>);
  });
  flush();
  return <div className="space-y-1.5 wrap-anywhere">{blocks}</div>;
}

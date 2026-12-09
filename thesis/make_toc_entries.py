# -*- coding: utf-8 -*-
"""从渲染后的 PDF 文本中定位 H1/H2 标题所在页码，生成静态目录数据。"""
import json
import re
import sys


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s).strip()


def main(md_path: str, txt_path: str, out_path: str) -> None:
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    headings = []
    for line in lines:
        if line.startswith("# "):
            headings.append((1, line[2:].strip()))
        elif line.startswith("## "):
            headings.append((2, line[3:].strip()))

    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read()
    pages = text.split("\f")
    # 跳过封面、摘要、目录，从正文第 4 页开始找
    start = 3

    entries = []
    missing = []
    for level, title in headings:
        target = norm(title)
        page_no = 0
        if target == "摘要":
            page_no = 2
            entries.append({"level": level, "title": title, "page": page_no})
            continue
        for i in range(start, len(pages)):
            found = False
            for raw in pages[i].splitlines():
                nl = norm(raw)
                if not nl:
                    continue
                if nl == target:
                    page_no = i + 1
                    found = True
                    break
                # 少数标题在 PDF 中可能带页眉或标点，允许前缀匹配
                if len(target) >= 8 and nl.startswith(target) and len(nl) <= len(target) + 6:
                    page_no = i + 1
                    found = True
                    break
            if found:
                break
        if page_no == 0:
            missing.append(title)
        entries.append({"level": level, "title": title, "page": page_no})

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

    print(f"headings={len(entries)} pages={len(pages)} missing={len(missing)}")
    for e in entries[:5]:
        print(e["level"], e["page"], e["title"].encode("unicode_escape").decode("ascii"))
    if missing:
        print("MISSING:")
        for m in missing:
            print(m.encode("unicode_escape").decode("ascii"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])

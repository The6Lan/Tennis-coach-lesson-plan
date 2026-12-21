#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取学员版教案 .docx，输出可用于教练版教案的素材（Markdown）。

用法：
    python3 read_student_docx.py --docx "Sam-2026-12-17教案.docx"

输出：
    1) 全文的 Markdown 还原（段落、项目符号、表格）；
    2) 单独抽出的「课后练习清单」表格与「下节课检验」句子，便于整段搬进教练版第五节。

依赖：python-docx（pip install python-docx）
"""

import argparse
import os
import sys

try:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    from docx.oxml.ns import qn
except ImportError:
    sys.exit("缺少 python-docx，请先执行：pip install python-docx")


def iter_blocks(doc):
    """按文档顺序返回段落与表格。"""
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def table_to_md(table):
    rows = []
    for row in table.rows:
        cells = [c.text.replace("\n", " ").strip() for c in row.cells]
        # 合并单元格会重复文字，去掉相邻重复
        dedup = []
        for c in cells:
            if not dedup or dedup[-1] != c:
                dedup.append(c)
        rows.append(dedup)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    lines = []
    for i, r in enumerate(rows):
        r = r + [""] * (width - len(r))
        lines.append("| " + " | ".join(r) + " |")
        if i == 0:
            lines.append("| " + " | ".join(["----"] * width) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="读取学员版教案 docx，输出教练版可用的 Markdown 素材")
    ap.add_argument("--docx", required=True, help="学员版 .docx 路径")
    args = ap.parse_args()

    path = os.path.abspath(args.docx)
    if not os.path.exists(path):
        sys.exit(f"找不到文件：{path}")

    doc = Document(path)

    print(f"# 学员版来源：{os.path.basename(path)}\n")
    print("## 一、全文还原\n")

    current_h1 = ""
    homework_tables = []
    closing = ""

    for block in iter_blocks(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if not text:
                continue
            style = block.style.name if block.style is not None else ""
            if style.startswith("Heading 1"):
                current_h1 = text
                print(f"\n### {text}\n")
            elif style.startswith("Heading 2"):
                print(f"\n**{text}**\n")
            elif "List" in style:
                print(f"- {text}")
            else:
                print(text)
                if current_h1.startswith("四、") and not closing:
                    closing = text
        else:
            md = table_to_md(block)
            print("\n" + md + "\n")
            if current_h1.startswith("四、"):
                homework_tables.append(md)

    print("\n---\n")
    print("## 二、课后练习清单（整段搬进教练版第五节）\n")
    if homework_tables:
        print(homework_tables[-1] + "\n")
    else:
        print("（未识别到「四、课后练习清单」表格，请检查学员版文档结构）\n")

    print("## 三、下节课检验（照搬）\n")
    print((closing or "（未识别到结尾高亮句，请手动补充）") + "\n")


if __name__ == "__main__":
    main()
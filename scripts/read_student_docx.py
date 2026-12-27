#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取学员版教案 .docx，输出可用于教练版教案的素材（Markdown）。

用法：
    python3 read_student_docx.py --docx "Sam-2026-12-17教案.docx"

输出：
    1) 全文的 Markdown 还原（段落、项目符号、表格、文本框内容）；
    2) 单独抽出的「课后练习清单」表格与「下节课检验」句子，便于作为教练版第五节的参考素材（不要求逐字一致）；
    3) 文末「提取核对」：说明标题 / 表格 / 下节课检验的识别依据与置信度。

提取原则：
    - 表格按 OOXML 行列结构还原：合并单元格用 gridSpan / vMerge 处理，不再按“相邻文字相同”去重；
    - 单元格内换行转为 <br>，竖线 | 转义为 \\|，保证 Markdown 表格不被破坏；
    - 支持正文、文本框（w:txbxContent）内的段落与表格，兼容 Choice / Fallback 重复；
    - 标题识别兼容 Word 样式名（Heading N / 标题 N）、styleId、outlineLvl 与“一、”式编号；
    - 课后练习表按表头 + 章节定位，不取“最后一张表”；下节课检验优先按关键词 / 高亮框定位；
    - 识别不到或存在歧义时明确报错并返回非 0 退出码，禁止靠猜测补全。

依赖：python-docx（pip install python-docx）
"""

import argparse
import os
import re
import sys

try:
    from docx import Document
    from docx.oxml.ns import qn
except ImportError:
    sys.exit("缺少 python-docx，请先执行：pip install python-docx")

MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
SECTION_RE = re.compile(r"^\s*([一二三四五六七八九十百]+)\s*[、.．]\s*(.+?)\s*$")
CLOSING_KEYWORD_RE = re.compile(r"(下节(?:课)?检验|下次(?:课)?检验)")
LIST_STYLE_RE = re.compile(r"(list|列表|项目符号)", re.I)
NUMBER_STYLE_RE = re.compile(r"(list\s*number|列表编号|编号)", re.I)


# ---------------------------------------------------------------------------
# 基础：样式、标题、段落、文本框
# ---------------------------------------------------------------------------

def build_style_map(doc):
    """styleId -> 样式名（兼容中文 Word 的“标题 1”等本地化名称）。"""
    mapping = {}
    try:
        for style in doc.styles:
            sid = getattr(style, "style_id", None)
            if sid:
                try:
                    mapping[sid] = style.name or sid
                except Exception:
                    mapping[sid] = sid
    except Exception:
        pass
    return mapping


def get_paragraph_style(p_el, style_map):
    pPr = p_el.find(qn("w:pPr"))
    if pPr is None:
        return "", ""
    pStyle = pPr.find(qn("w:pStyle"))
    if pStyle is None:
        return "", ""
    sid = pStyle.get(qn("w:val")) or ""
    return sid, style_map.get(sid, sid)


def styled_heading_level(p_el, style_id, style_name):
    """从 outlineLvl / 样式名 / styleId 判断标题级别（1-6），识别不到返回 0。"""
    pPr = p_el.find(qn("w:pPr"))
    if pPr is not None:
        outline = pPr.find(qn("w:outlineLvl"))
        if outline is not None:
            try:
                level = int(outline.get(qn("w:val"))) + 1
                if 1 <= level <= 6:
                    return level
            except (TypeError, ValueError):
                pass
    for candidate in (style_name, style_id):
        if not candidate:
            continue
        m = re.search(r"(?:heading|标题|標題)\s*([1-6])\b", str(candidate).strip(), re.I)
        if m:
            return int(m.group(1))
    return 0


def paragraph_info(p_el, style_map, text):
    """返回 (heading_level, style_name, heading_source)。"""
    style_id, style_name = get_paragraph_style(p_el, style_map)
    level = styled_heading_level(p_el, style_id, style_name)
    if level:
        return level, style_name, "样式/大纲级别"
    if SECTION_RE.match(text) and len(text) <= 40:
        return 1, style_name, "编号格式（无一/二级标题样式）"
    return 0, style_name, ""


def extract_text_excluding_textboxes(el):
    """按文档顺序提取文字，跳过 w:txbxContent（文本框另行处理，避免混进正文）。"""
    parts = []

    def walk(node):
        for child in node:
            tag = child.tag
            if tag == qn("w:txbxContent"):
                continue
            if tag == qn("w:t"):
                parts.append(child.text or "")
            elif tag == qn("w:tab"):
                parts.append("\t")
            elif tag in (qn("w:br"), qn("w:cr")):
                parts.append("\n")
            else:
                walk(child)

    walk(el)
    return "".join(parts)


def _fallback_ancestor(el):
    parent = el.getparent()
    while parent is not None:
        if parent.tag == f"{{{MC_NS}}}Fallback":
            return parent
        parent = parent.getparent()
    return None


def _fallback_has_choice(fallback):
    parent = fallback.getparent()
    if parent is None or parent.tag != f"{{{MC_NS}}}AlternateContent":
        return False
    for choice in parent.findall(f"{{{MC_NS}}}Choice"):
        if choice.find(".//" + qn("w:txbxContent")) is not None:
            return True
    return False


def iter_textboxes(element):
    """找出元素内的文本框内容块；跳过 mc:Fallback 中与 Choice 重复的内容。"""
    seen = set()
    for tx in element.iter(qn("w:txbxContent")):
        fb = _fallback_ancestor(tx)
        if fb is not None and _fallback_has_choice(fb):
            continue
        key = "".join(t.text or "" for t in tx.iter(qn("w:t"))).strip()
        if not key or key in seen:
            continue
        seen.add(key)
        yield tx


def collect_blocks(container, source, blocks, stats, depth=0):
    """按文档顺序收集段落 / 表格；文本框内的块递归插入到所在段落之后。"""
    if depth > 8:
        return
    for child in container.iterchildren():
        if child.tag == qn("w:p"):
            blocks.append({"kind": "p", "el": child, "source": source})
            for tx in iter_textboxes(child):
                stats["textboxes"] += 1
                collect_blocks(tx, "textbox", blocks, stats, depth + 1)
        elif child.tag == qn("w:tbl"):
            blocks.append({"kind": "tbl", "el": child, "source": source})


def classify_section(title):
    """按章节标题文字判断用途，不依赖“四、”这种编号。"""
    norm = re.sub(r"\s+", "", title or "")
    if any(k in norm for k in ("课后练习", "练习清单", "课后作业", "作业清单")):
        return "homework"
    if ("下节课" in norm or "下次课" in norm) and "检验" in norm:
        return "closing"
    if "常见错误" in norm or "错误提醒" in norm:
        return "mistakes"
    if "动作要点" in norm or "技术要点" in norm:
        return "keypoints"
    if "目标" in norm:
        return "goals"
    return "other"


def paragraph_is_list(style_name):
    return bool(LIST_STYLE_RE.search(style_name or ""))


def paragraph_is_highlighted(p_el):
    pPr = p_el.find(qn("w:pPr"))
    if pPr is None:
        return False
    if pPr.find(qn("w:pBdr")) is not None:
        return True
    shd = pPr.find(qn("w:shd"))
    if shd is not None:
        fill = (shd.get(qn("w:fill")) or "").upper()
        if fill and fill not in ("AUTO", "FFFFFF"):
            return True
    return False


# ---------------------------------------------------------------------------
# 表格：按 OOXML gridSpan / vMerge 还原，单元格内容做 Markdown 转义
# ---------------------------------------------------------------------------

def escape_md_cell(value):
    """单元格转 Markdown：换行 -> <br>，竖线 | -> \\|。"""
    value = (value or "").replace("\u00a0", " ")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = value.replace("|", "\\|")
    lines = [ln.strip() for ln in value.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "<br>".join(lines)


def paragraph_text_for_cell(p_el, style_map):
    parts = []
    main = extract_text_excluding_textboxes(p_el)
    main = re.sub(r"[ \t]+", " ", main).strip()
    if main:
        _, style_name = get_paragraph_style(p_el, style_map)
        prefix = ""
        if paragraph_is_list(style_name):
            prefix = "• "
        elif NUMBER_STYLE_RE.search(style_name or ""):
            prefix = "1. "
        parts.append(prefix + main)
    for tx in iter_textboxes(p_el):
        for inner_p in tx.iter(qn("w:p")):
            inner = extract_text_excluding_textboxes(inner_p)
            inner = re.sub(r"[ \t]+", " ", inner).strip()
            if inner:
                parts.append(inner)
    return "\n".join(parts)


def cell_text(tc_el, style_map):
    parts = []
    for child in tc_el.iterchildren():
        if child.tag == qn("w:p"):
            text = paragraph_text_for_cell(child, style_map)
            if text:
                parts.append(text)
        elif child.tag == qn("w:tbl"):
            # 嵌套表格：压平成每行“a / b / c”
            for row in table_grid(child, style_map):
                row_text = " / ".join(c for c in row if c)
                if row_text:
                    parts.append(row_text)
    return "\n".join(parts)


def table_grid(tbl_el, style_map):
    """返回逻辑矩形网格。横向合并：起始格保留内容、后续列留空；纵向合并：仅起始行保留内容、续行留空。"""
    rows = []
    for tr in tbl_el.findall(qn("w:tr")):
        trPr = tr.find(qn("w:trPr"))
        grid_before = grid_after = 0
        if trPr is not None:
            gb = trPr.find(qn("w:gridBefore"))
            ga = trPr.find(qn("w:gridAfter"))
            try:
                grid_before = int(gb.get(qn("w:val"))) if gb is not None else 0
            except (TypeError, ValueError):
                grid_before = 0
            try:
                grid_after = int(ga.get(qn("w:val"))) if ga is not None else 0
            except (TypeError, ValueError):
                grid_after = 0

        row = [""] * max(grid_before, 0)
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.find(qn("w:tcPr"))
            span = 1
            vmerge_state = None
            if tcPr is not None:
                gs = tcPr.find(qn("w:gridSpan"))
                if gs is not None:
                    try:
                        span = max(int(gs.get(qn("w:val"))), 1)
                    except (TypeError, ValueError):
                        span = 1
                vm = tcPr.find(qn("w:vMerge"))
                if vm is not None:
                    vmerge_state = "restart" if vm.get(qn("w:val")) == "restart" else "continue"
            if vmerge_state == "continue":
                content = ""
            else:
                content = cell_text(tc, style_map)
            row.append(content)
            row.extend([""] * (span - 1))
        row.extend([""] * max(grid_after, 0))
        rows.append(row)

    width = max((len(r) for r in rows), default=0)
    for row in rows:
        row.extend([""] * (width - len(row)))
    return rows


def table_to_md(rows):
    if not rows or not any(any(c for c in r) for r in rows):
        return ""
    width = max(len(r) for r in rows)
    lines = []
    for i, row in enumerate(rows):
        cells = [escape_md_cell(c) for c in row] + [""] * (width - len(row))
        lines.append("| " + " | ".join(cells) + " |")
        if i == 0:
            lines.append("| " + " | ".join(["----"] * width) + " |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 定位：课后练习表 & 下节课检验
# ---------------------------------------------------------------------------

def score_homework_header(header):
    """按表头给课后练习表打分，返回 (raw_score, reasons)。"""
    norm = [re.sub(r"\s+", "", h or "") for h in header]
    joined = "|".join(norm)
    score = 0
    reasons = []
    if len(norm) == 3:
        score += 1
        reasons.append("3 列")
    if any(k in joined for k in ("完成", "打卡")):
        score += 2
        reasons.append("含“完成”列")
    if any(k in joined for k in ("练什么", "练习", "作业", "内容")):
        score += 2
        reasons.append("含“练什么/练习”列")
    if any(k in joined for k in ("达标", "标准", "要求")):
        score += 2
        reasons.append("含“达标标准”列")
    return score, reasons


def select_homework_table(table_records):
    """返回 (table_record | None, confidence, message, candidates)。"""
    candidates = []
    for t in table_records:
        if not t["rows"]:
            continue
        raw_score, reasons = score_homework_header(t["rows"][0])
        score = raw_score
        if t["section"] == "homework":
            score += 3
            reasons = reasons + ["位于课后练习章节"]
        if score >= 4:
            candidates.append((score, raw_score, reasons, t))
    if not candidates:
        return None, "failed", "未找到表头匹配的课后练习表（需要“完成 / 练什么 / 达标标准”类列）", []

    candidates.sort(key=lambda x: (x[0], x[3]["index"]), reverse=True)
    best = candidates[0]
    tied = [c for c in candidates if c[0] == best[0]]
    if len(tied) > 1:
        return None, "failed", f"存在 {len(tied)} 个同样匹配的候选表，无法确定哪个是课后练习表", tied
    confidence = "high" if best[1] >= 5 else "medium"
    msg = "；".join(best[2])
    return best[3], confidence, msg, candidates


def select_closing(paragraphs, table_index):
    """返回 (paragraph_record | None, confidence, message)。"""
    non_heading = [p for p in paragraphs if p["level"] == 0 and p["text"]]
    after = [p for p in paragraphs if table_index is not None and p["index"] > table_index and p["text"]]

    # 1) 明确出现“下节课检验 / 下次课检验”字样的普通段落
    kw = [p for p in non_heading if CLOSING_KEYWORD_RE.search(p["text"])]
    if len(kw) == 1:
        return kw[0], "high", "段落含“下节课检验 / 下次课检验”字样"
    if len(kw) > 1:
        after_kw = [p for p in kw if table_index is not None and p["index"] > table_index]
        pick = (after_kw or kw)[-1]
        return pick, "medium", f"有 {len(kw)} 个段落含“下节课检验”，取最后一个，请人工核对"

    # 2) 标题为“下节课检验”的章节 → 取该章节下第一段
    closing_headings = [p for p in paragraphs if p["level"] > 0 and classify_section(p["text"]) == "closing"]
    if closing_headings:
        h = closing_headings[0]
        next_ps = [p for p in paragraphs if p["index"] > h["index"] and p["text"] and p["level"] == 0]
        if next_ps:
            return next_ps[0], "high", "“下节课检验”章节下第一段"

    # 3) 课后练习表之后的高亮框段落（学员版固定把结尾高亮框放在最后）
    highlighted = [p for p in after if p["highlighted"]]
    if len(highlighted) == 1:
        return highlighted[0], "high", "课后练习表后的高亮框段落"
    if len(highlighted) > 1:
        return highlighted[-1], "medium", f"课后练习表后有 {len(highlighted)} 个高亮段落，取最后一个，请人工核对"

    # 4) 最后兜底：表格后最后一个普通段落（低置信度，必须人工核对）
    candidates = [p for p in after if p["level"] == 0]
    if candidates:
        return candidates[-1], "low", "课后练习表后最后一个普通段落（低置信度，请人工核对）"

    return None, "failed", "未找到下节课检验段落"


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="读取学员版教案 docx，输出教练版可用的 Markdown 素材")
    ap.add_argument("--docx", required=True, help="学员版 .docx 路径")
    args = ap.parse_args()

    path = os.path.abspath(os.path.expanduser(args.docx))
    if not os.path.exists(path):
        sys.exit(f"找不到文件：{path}")
    if not path.lower().endswith(".docx"):
        sys.exit(f"不是 .docx 文件：{path}")

    size_mb = os.path.getsize(path) / (1024 * 1024)
    if size_mb > 20:
        sys.exit(f"文件过大（{size_mb:.1f} MB），超过 20 MB 上限；请先在 Word 中精简或另存后再试。")

    try:
        doc = Document(path)
    except Exception as e:
        sys.exit(f"无法读取 docx（文件损坏或被加密？）：{e}")

    style_map = build_style_map(doc)
    blocks = []
    stats = {"textboxes": 0}
    collect_blocks(doc.element.body, "body", blocks, stats)

    paragraphs = []
    table_records = []
    current_section = ""
    heading_count = 0
    inferred_heading_count = 0

    # 第一遍：识别章节、标题、段落与表格记录
    for idx, block in enumerate(blocks):
        if block["kind"] == "p":
            p_el = block["el"]
            text = extract_text_excluding_textboxes(p_el).strip()
            if not text:
                continue
            level, style_name, heading_source = paragraph_info(p_el, style_map, text)
            section = classify_section(text)
            if level > 0:
                heading_count += 1
                if heading_source and heading_source != "样式/大纲级别":
                    inferred_heading_count += 1
                if section != "other":
                    current_section = section
            elif section != "other" and len(text) <= 40 and not current_section:
                # 章节标题没套样式、也没写成“一、”，仍按文字识别
                current_section = section

            paragraphs.append({
                "index": idx,
                "text": text,
                "level": level,
                "highlighted": paragraph_is_highlighted(p_el),
                "source": block["source"],
            })
        else:
            tbl_el = block["el"]
            rows = table_grid(tbl_el, style_map)
            md = table_to_md(rows)
            if md:
                table_records.append({
                    "index": idx,
                    "rows": rows,
                    "md": md,
                    "section": current_section,
                    "source": block["source"],
                })

    # 第二遍：按文档顺序输出全文 Markdown
    full_lines = []
    for idx, block in enumerate(blocks):
        if block["kind"] == "p":
            p_el = block["el"]
            text = extract_text_excluding_textboxes(p_el).strip()
            if not text:
                continue
            level, style_name, _ = paragraph_info(p_el, style_map, text)
            if level == 1:
                full_lines.append(f"\n### {text}\n")
            elif level >= 2:
                full_lines.append(f"\n**{text}**\n")
            elif paragraph_is_list(style_name):
                full_lines.append(f"- {text}")
            elif NUMBER_STYLE_RE.search(style_name or ""):
                full_lines.append(f"1. {text}")
            else:
                full_lines.append(text)
        else:
            rows = table_grid(block["el"], style_map)
            md = table_to_md(rows)
            if md:
                full_lines.append("\n" + md + "\n")

    homework, hw_conf, hw_msg, hw_cands = select_homework_table(table_records)
    table_index = homework["index"] if homework else None
    closing, cl_conf, cl_msg = select_closing(paragraphs, table_index)

    print(f"# 学员版来源：{os.path.basename(path)}\n")
    print("## 一、全文还原\n")
    print("\n".join(full_lines).strip() + "\n")
    print("\n---\n")
    print("## 二、课后练习清单（可参考，不要求逐字照搬进教练版第五节）\n")
    if homework:
        print(homework["md"] + "\n")
    else:
        print("（未可靠识别到「课后练习清单」表格，禁止根据上下文猜测补全；请人工核对学员版文档）\n")

    print("## 三、下节课检验（可参考）\n")
    if closing:
        print(closing["text"] + "\n")
    else:
        print("（未可靠识别到「下节课检验」段落，禁止根据上下文猜测补全；请人工核对学员版文档）\n")

    print("\n---\n")
    print("## 四、提取核对（交付前必读）\n")
    print(f"- 识别的标题段落数：{heading_count}（其中 {inferred_heading_count} 个按“一、”编号格式识别）")
    print(f"- 文本框：{stats['textboxes']} 处" + ("（已并入全文还原）" if stats["textboxes"] else ""))
    if homework:
        print(f"- 课后练习表：已定位（置信度：{hw_conf}；依据：{hw_msg}；块序号 {homework['index']}）")
    else:
        print(f"- 课后练习表：未可靠定位（{hw_msg}）")
        for score, raw, reasons, t in hw_cands:
            header = " / ".join(c or "" for c in t["rows"][0])
            print(f"  - 候选：块序号 {t['index']}，表头「{header}」，依据：{'；'.join(reasons)}")
    if closing:
        print(f"- 下节课检验：已定位（置信度：{cl_conf}；依据：{cl_msg}；块序号 {closing['index']}）")
    else:
        print(f"- 下节课检验：未可靠定位（{cl_msg}）")

    problems = []
    if not homework or hw_conf != "high":
        problems.append("课后练习表未达到高置信度定位")
    if not closing or cl_conf != "high":
        problems.append("下节课检验未达到高置信度定位")
    if problems:
        print("")
        print("⚠️ 提取结果需人工核对，禁止直接猜测补全：" + "；".join(problems) + "。")
        print("   请在 Word 中确认对应内容，或把上述内容位置整理清楚后重新生成文档。")
        sys.exit(2)


if __name__ == "__main__":
    main()
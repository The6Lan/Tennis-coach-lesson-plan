#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为「教练版教案」创建目录骨架：两个文件夹 + 五类知识库类别文件夹 + 主文档骨架 + 知识库索引。

不预建知识库卡片：一卡一文件（一个知识点一个 md，按知识点命名），只有本课有内容的类别才建卡片文件；
无内容的类别不建文件，索引写「本课无内容」。教练知识库/00-知识库索引.md 不存在时创建空表骨架，
已存在则保留（跨课累积，不覆盖）。
反馈记录（教练版教案/<学员>-<YYYY-MM-DD>-反馈记录.md）也不预建：有教练对 AI 实质建议的
修改 / 明确认可时按 references/feedback-record-guide.md 创建；无反馈时主文档指针写「本课无反馈记录」。
主文档骨架自带一行反馈记录指针占位，收尾时替换为实际指针或「本课无反馈记录」。

用法：
    python3 init_lesson.py \
        --date 2026-12-17 --topic "正反手衔接脚步练习" --student "Sam" \
        [--dir "/其他项目目录"] [--seq 二] [--overwrite backup|confirm]

默认项目目录：~/Documents/Obsidian/网球🎾教学/教学分析与改进（脚本内用 os.path.expanduser 展开 ~ 为用户主目录）
（不传 --dir 时就写到这个目录；只有用户当轮明确指定其他目录时才传 --dir）。

规则：
- --date 必须是 YYYY-MM-DD 格式的真实日期；
- --student / --topic 不能为空、不能含换行；用于文件名时会自动做安全处理
  （去掉路径分隔符和其他非法字符，避免生成文件跑到目录外）；
- 同一天同一学员第 2 节起，传 --seq 二（或 三…），文件名在「教练版教案」「反馈记录」后加（二）；第一份不传 --seq；
- 主文档已存在时默认不覆盖：只报告「已存在，未覆盖」；
- 要覆盖必须显式指定 --overwrite backup（先把原文件备份为带时间戳的 .bak 文件再覆盖）
  或 --overwrite confirm（明确确认直接覆盖，不备份）；不再提供无条件的 --force；
- 运行结束后输出主文档、原文件备份（如有）、反馈记录（按需创建）与知识库目录的绝对路径。
"""

import argparse
import os
import re
import shutil
import tempfile
import unicodedata
from datetime import datetime
from string import Formatter

DEFAULT_PROJECT_DIR = os.path.expanduser("~/Documents/Obsidian/网球🎾教学/教学分析与改进")

CATEGORIES = [
    "技术知识研究",
    "教学问题与解释",
    "教学经验与方法",
    "待解决问题与探索",
    "教学体系与创新",
]

MAIN_TEMPLATE = """***

主题：{topic}

日期: {date}

学员: {student}

初学起点：待补充

授课形式: 待补充

时长: 待补充

标签: \\[待补充]

***

> 反馈记录：待补充（有教练修改 / 认可 AI 实质建议时创建同名反馈记录并写指针；没有则写「本课无反馈记录」）

## 一、教学目标

### 技术目标

（学生要做到什么动作）

* 待补充（句首标【教练判断】或【AI 分析】）

### 认知与态度目标

（学生要形成什么意识和能力）

* 待补充（句首标【教练判断】或【AI 分析】）

## 二、主要内容和延伸内容

| 类别   | 内容 |
| ---- | ---- |
| 主要内容 | 【教练判断 / AI 分析】待补充 |
| 延伸内容 | 【教练判断 / AI 分析】待补充 |

## 三、问题的发现、解决与检验

| 学员实际表现 | 教练对问题的判断 | AI 提出的其他可能原因 | 纠正方法及来源 | 最终采用的教学方案 | 检验标准 / 实际结果 |
| ---- | ---- | ---- | ---- | ---- | ---- |
| 【教练观察】待补充 | 【教练判断】待补充 | 【AI 分析 / 争议/待验证 / 无】待补充 | 【教练判断 / AI 分析】待补充 | 【最终教学决策】待补充 | 标准：【教练判断 / AI 分析】待补充<br>结果：【教练观察 / 待反馈】待补充 |

## 四、教学流程与时间记录

| 固定环节 | 时间记录 | 教学内容 | 组织方式 / 教练要点 | 动态调整与原因 |
| ---- | ---- | ---- | ---- | ---- |
| 热身 | 待填 | 待填 | 待填 | 待填 |
| 复习旧内容 | 待填 | 待填 | 待填 | 待填 |
| 新授内容 | 待填 | 待填 | 待填 | 待填 |
| 分解练习 | 待填 | 待填 | 待填 | 待填 |
| 组合练习 | 待填 | 待填 | 待填 | 待填 |
| 对抗 / 衔接 | 待填 | 待填 | 待填 | 待填 |
| 放松与总结 | 待填 | 待填 | 待填 | 待填 |

## 五、课后作业

| 完成 | 练什么 | 达标标准（数量 + 感觉） |
| ---- | ---- | ---- |
| □ | 待补充（以教练口述 / 原始素材为主；有学员版可参考，不要求一致；AI 补充标【AI 分析】） | 待补充 |

**下节课检验**：待补充。

**完成情况反馈（由学员反馈）**

| 反馈项 | 学员反馈 |
| ---- | ---- |
| 是否完成？ | 待反馈 |
| 完成时遇到什么问题？ | 待反馈 |
| 哪个动作仍然不稳定？ | 待反馈 |

## 六、下次课调整方向

* 待补充（句首标【教练判断】或【AI 分析】）

## 七、教练知识库记录

| 类别 | 本课新建 / 更新卡片 | 验证状态 | 动作 |
| ---- | ---- | ---- | ---- |
{index_rows}

"""

INDEX_TEMPLATE = """# 教练知识库索引

> 一卡一文件：一个知识点一张卡片，存放在对应类别文件夹下，文件名即知识点。本表按类别汇总全部卡片，跨课复用；新建 / 更新卡片后同步本表（与卡片 frontmatter 的验证状态保持一致）。

> 最后更新：待填

## 技术知识研究

| 卡片 | 核心问题 | 验证状态 | 最后更新 |
| ---- | ---- | ---- | ---- |

## 教学问题与解释

| 卡片 | 核心问题 | 验证状态 | 最后更新 |
| ---- | ---- | ---- | ---- |

## 教学经验与方法

| 卡片 | 核心问题 | 验证状态 | 最后更新 |
| ---- | ---- | ---- | ---- |

## 待解决问题与探索

| 卡片 | 核心问题 | 验证状态 | 最后更新 |
| ---- | ---- | ---- | ---- |

## 教学体系与创新

| 卡片 | 核心问题 | 验证状态 | 最后更新 |
| ---- | ---- | ---- | ---- |
"""

TEMPLATE_FIELDS = {"topic", "date", "student", "index_rows"}
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def parse_date(value):
    """校验日期：必须是 YYYY-MM-DD 且是真实存在的日期。"""
    value = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise argparse.ArgumentTypeError(
            "日期格式必须为 YYYY-MM-DD（例如 2026-12-17）"
        )
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"日期不合法：{value}（请检查月份和日期）"
        )
    return value


def clean_text(value, label):
    """清理参数：去首尾空白、把换行/制表符折成空格、合并连续空格，不能为空。"""
    value = value.strip()
    value = re.sub(r"[\r\n\t]+", " ", value)
    value = re.sub(r" {2,}", " ", value)
    if not value:
        raise argparse.ArgumentTypeError(f"{label}不能为空")
    return value


def sanitize_filename_component(value, fallback="未命名", max_length=80):
    """把参数处理成安全的文件名片段：不含路径分隔符和非法字符，不能是 . / ..。"""
    value = unicodedata.normalize("NFC", value)
    value = re.sub(r"[\x00-\x1f\x7f]", "", value)
    value = re.sub(r'[<>:"/\\|?*]', "_", value)
    value = re.sub(r"\s+", " ", value).strip().strip(".").strip()
    if not value:
        value = fallback
    if value.split(".")[0].upper() in WINDOWS_RESERVED_NAMES:
        value = f"{value}_"
    value = value[:max_length].rstrip(" .")
    return value or fallback


def check_template_consistency():
    """确保模板占位符与代码传入的参数完全一致，避免漏传或残留 {占位符}。"""
    fields = {
        field_name
        for _, field_name, _, _ in Formatter().parse(MAIN_TEMPLATE)
        if field_name
    }
    if fields != TEMPLATE_FIELDS:
        raise RuntimeError(
            "主文档模板占位符与参数不一致："
            f"模板={sorted(fields)}，参数={sorted(TEMPLATE_FIELDS)}"
        )


def atomic_write(path, content):
    """先写同目录临时文件再替换，避免写一半损坏目标文件。"""
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".md", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def make_backup_path(path):
    """生成不重名的备份路径：<原名>.bak-YYYYMMDD-HHMMSS.md（同目录）。"""
    base, ext = os.path.splitext(path)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = f"{base}.bak-{stamp}{ext}"
    index = 2
    while os.path.exists(candidate):
        candidate = f"{base}.bak-{stamp}-{index}{ext}"
        index += 1
    return candidate


def write_main_file(path, content, overwrite=None):
    """写主文档；已存在时默认不覆盖。

    返回 (status, backup_path)：
    - 新文件：("已创建", None)
    - 已存在且 overwrite=None：("已存在，未覆盖", None)
    - overwrite="backup"：先备份再覆盖 → ("已备份并覆盖", 备份路径)
    - overwrite="confirm"：确认直接覆盖 → ("已确认覆盖", None)
    """
    if os.path.isdir(path):
        raise RuntimeError(f"目标路径是文件夹，无法写入主文档：{path}")

    if os.path.exists(path):
        if overwrite is None:
            return "已存在，未覆盖", None
        backup_path = None
        if overwrite == "backup":
            backup_path = make_backup_path(path)
            shutil.copy2(path, backup_path)
        atomic_write(path, content)
        status = "已备份并覆盖" if overwrite == "backup" else "已确认覆盖"
        return status, backup_path

    atomic_write(path, content)
    return "已创建", None


def main():
    ap = argparse.ArgumentParser(description="创建教练版教案目录骨架")
    ap.add_argument(
        "--dir",
        default=DEFAULT_PROJECT_DIR,
        help=f"用户项目目录（默认固定为：{DEFAULT_PROJECT_DIR}；只有用户当轮明确指定其他目录时才传）",
    )
    ap.add_argument("--date", required=True, type=parse_date, help="上课日期，格式 YYYY-MM-DD，须为真实日期")
    ap.add_argument(
        "--topic",
        required=True,
        type=lambda v: clean_text(v, "课程主题"),
        help="课程主题（不能为空，不能含换行）",
    )
    ap.add_argument(
        "--student",
        required=True,
        type=lambda v: clean_text(v, "学员称呼"),
        help="学员称呼（不能为空，不能含换行；用于文件名时会自动安全处理）",
    )
    ap.add_argument(
        "--seq",
        default=None,
        help="当天第 2 节起的序号（中文数字，如 二/三），文件名在「教练版教案」「反馈记录」后加（序号）；第一份不传",
    )
    ap.add_argument(
        "--overwrite",
        choices=("backup", "confirm"),
        default=None,
        help="主文档已存在时的覆盖方式：backup=先备份原文件再覆盖；confirm=确认直接覆盖；不传则默认不覆盖",
    )
    args = ap.parse_args()

    check_template_consistency()

    root = os.path.abspath(os.path.expanduser(args.dir))
    os.makedirs(root, exist_ok=True)

    plan_dir = os.path.join(root, "教练版教案")
    kb_root = os.path.join(root, "教练知识库")
    os.makedirs(plan_dir, exist_ok=True)

    index_rows = []
    category_dirs = []
    for cat in CATEGORIES:
        cat_dir = os.path.join(kb_root, cat)
        os.makedirs(cat_dir, exist_ok=True)
        category_dirs.append(cat_dir)
        index_rows.append(f"| {cat} | 待补充（卡片链接；新建/更新） | 待补充 | 待补充 |")

    index_file = os.path.join(kb_root, "00-知识库索引.md")
    if os.path.exists(index_file):
        index_status = "已存在，未覆盖"
    else:
        atomic_write(index_file, INDEX_TEMPLATE)
        index_status = "已创建"

    student_in_filename = sanitize_filename_component(args.student)
    seq_suffix = f"（{args.seq}）" if args.seq else ""
    main_file = os.path.join(plan_dir, f"{student_in_filename}-{args.date}-教练版教案{seq_suffix}.md")
    feedback_file = os.path.join(plan_dir, f"{student_in_filename}-{args.date}-反馈记录{seq_suffix}.md")

    content = MAIN_TEMPLATE.format(
        topic=args.topic,
        date=args.date,
        student=args.student,
        index_rows="\n".join(index_rows),
    )
    status, backup_path = write_main_file(main_file, content, overwrite=args.overwrite)

    print("\n执行结果：")
    print(f"  主文档路径：{main_file}")
    print(f"  主文档状态：{status}")
    if backup_path:
        print(f"  原文件备份：{backup_path}")
    if status == "已存在，未覆盖":
        print("  提示：未覆盖已有主文档。需要覆盖请显式使用 --overwrite backup（先备份再覆盖）或 --overwrite confirm（确认直接覆盖）。")
    if student_in_filename != args.student:
        print(f"  文件名安全处理：学员称呼“{args.student}”在文件名中使用“{student_in_filename}”")
    print(f"  反馈记录路径（按需创建，未预建）：{feedback_file}")
    print(f"  知识库目录：{kb_root}")
    print(f"  知识库索引：{index_file}（{index_status}）")
    print("  知识库类别目录：")
    for cat_dir in category_dirs:
        print(f"    - {cat_dir}")


if __name__ == "__main__":
    main()
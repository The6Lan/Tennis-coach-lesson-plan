#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为「教练版教案」创建目录骨架：两个文件夹 + 五类知识库类别文件夹 + 主文档骨架。

不预建知识库文件：只有本课有内容的类别才建文件（无内容的类别不建文件，索引写「本课无内容」）。
反馈记录（教练版教案/<学员>-<YYYY-MM-DD>-反馈记录.md）也不预建：有教练对 AI 实质建议的
修改 / 明确认可时按 references/feedback-record-guide.md 创建；无反馈时主文档指针写「本课无反馈记录」。
主文档骨架自带一行反馈记录指针占位，收尾时替换为实际指针或「本课无反馈记录」。

用法：
    python3 init_lesson.py --dir "/path/to/项目目录" \
        --date 2026-12-17 --topic "正反手衔接脚步练习" --student "Sam" \
        [--force]

已存在的文件默认不覆盖（只补建缺的），避免冲掉已写好的内容。
"""

import argparse
import os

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

## 五、课后作业（有学员版时与学员版一致）

| 完成 | 练什么 | 达标标准（数量 + 感觉） |
| ---- | ---- | ---- |
| □ | 待补充（有学员版则从学员版读取；无学员版按课堂内容起草并标【AI 分析】） | 待补充 |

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

| 类别 | 文件 | 本课条目 |
| ---- | ---- | ---- |
{index_rows}

"""

def write_if_absent(path, content, force=False):
    if os.path.exists(path) and not force:
        print(f"跳过（已存在）：{path}")
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"已创建：{path}")
    return True


def main():
    ap = argparse.ArgumentParser(description="创建教练版教案目录骨架")
    ap.add_argument("--dir", required=True, help="用户项目目录")
    ap.add_argument("--date", required=True, help="上课日期 YYYY-MM-DD")
    ap.add_argument("--topic", required=True, help="课程主题")
    ap.add_argument("--student", required=True, help="学员称呼")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的文件")
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.dir))
    os.makedirs(root, exist_ok=True)

    plan_dir = os.path.join(root, "教练版教案")
    kb_root = os.path.join(root, "教练知识库")
    os.makedirs(plan_dir, exist_ok=True)

    index_rows = []
    for cat in CATEGORIES:
        cat_dir = os.path.join(kb_root, cat)
        os.makedirs(cat_dir, exist_ok=True)
        index_rows.append(f"| {cat} | 待补充 | 待补充（条目名；验证状态） |")

    main_file = os.path.join(plan_dir, f"{args.student}-{args.date}-教练版教案.md")
    write_if_absent(
        main_file,
        MAIN_TEMPLATE.format(
            topic=args.topic,
            date=args.date,
            student=args.student,
            index_rows="\n".join(index_rows),
        ),
        force=args.force,
    )

    print("\n完成。主文档：", main_file)
    print("知识库目录：", kb_root)
    print("反馈记录（按需创建，未预建）：", os.path.join(plan_dir, f"{args.student}-{args.date}-反馈记录.md"))


if __name__ == "__main__":
    main()
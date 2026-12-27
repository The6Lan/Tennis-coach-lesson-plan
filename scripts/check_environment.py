#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 coach-lesson-plan 的运行环境，返回 ready / partial。

用法：
    python3 check_environment.py

退出码：
    0 = ready（核心 + 可选依赖齐全）
    1 = partial（缺可选依赖 python-docx，核心流程可用，学员版参考功能降级）

说明：
    本脚本只做只读检查，不安装、不下载、不修改任何配置。
    本 Skill 无必需第三方依赖（核心流程仅用 Python 标准库），也不依赖远程服务，
    因此只区分 ready / partial 两态，不会出现 needs_setup（缺必需依赖）或 unavailable（服务故障）。
"""
import sys


def check_python_docx():
    try:
        import docx  # noqa: F401
        return True
    except ImportError:
        return False


def main():
    has_docx = check_python_docx()
    print("环境检查结果：")
    if has_docx:
        print("  python-docx：可用")
        print("  结论：ready（核心流程 + 学员版参考均可正常使用）")
        return 0
    print("  python-docx：缺失")
    print("  结论：partial（核心流程可用；学员版 .docx 参考功能降级，请按 A 原始素材 / 教练口述整理）")
    print("  安装：pip install python-docx")
    return 1


if __name__ == "__main__":
    sys.exit(main())

# 环境依赖与降级说明

本 Skill 核心流程（生成教练版教案 + 知识库归档）不依赖任何第三方库，只需 Python 3.10+ 与标准库。

## 可选依赖：python-docx

仅「读取学员版 .docx 作参考」这一个功能用到：

- 用途：`scripts/read_student_docx.py` 从学员版教案 .docx 提取课后练习、下节课检验等素材。
- 安装：`pip install python-docx`
- 官网：https://python-docx.readthedocs.io/
- 文档：https://python-docx.readthedocs.io/en/latest/

## 环境检查

每次进入第 2 步前运行：

```bash
python3 <skill目录>/scripts/check_environment.py
```

- `ready`：python-docx 可用，正常读学员版。
- `partial`：缺 python-docx，跳过学员版 docx 参考，直接按 A 原始素材 + 教练口述整理，交付说明注明「学员版参考功能未启用」。

## 降级原则

- 学员版 .docx 本就是**可选参考，不是必读项**，缺失不影响核心教案生成。
- 缺 python-docx 时绝不猜测补全学员版内容，改用 A 原始素材 / 教练口述，缺处写「待补充」。

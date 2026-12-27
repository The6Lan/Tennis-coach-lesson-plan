# 教练版网球教案 Skill（coach-lesson-plan）

把网球教练口述的「一个学员、一节课」整理成教练自用的完整教学记录（Markdown），并把本节课产生的知识点按 5 类归档成单知识点卡片（一张卡一个文件、文件名即知识点、跨课合并）。

## 触发方式

对助手说「教练版教案」「这节课的教练记录」「教学反思整理」「教练知识库」「把这节课记成教练版」即可。

## 输出

- **完整教学记录**：`教练版教案/<学员>-<日期>-教练版教案.md`（七节：教学目标 / 主要内容与延伸 / 问题发现解决检验 / 教学流程与时间 / 课后作业 / 下次课调整 / 知识库索引）。
- **单知识点卡片**：`教练知识库/<五类>/<知识点标题>.md` + `00-知识库索引.md`。
- **反馈记录**（有教练修改 / 认可 AI 建议时）：`教练版教案/<学员>-<日期>-反馈记录.md`。

只做教练版 Markdown，不做学员版、不做 Word、不做示意图。

## 目录结构

```
coach-lesson-plan/
├── SKILL.md                       # 主流程与规范
├── references/
│   ├── content-guide.md           # 七节写作规范 + 成稿前自检清单
│   ├── knowledge-base-guide.md    # 单知识点卡片规范
│   ├── feedback-record-guide.md   # 教练反馈记录规范
│   ├── feedback-routing.md        # 写作能力类反馈 → 教练规则/ 的判据
│   ├── question-bank.md           # 向教练提问的题库
│   └── setup-guide.md             # python-docx 安装与环境检查
├── scripts/
│   ├── init_lesson.py             # 建目录骨架与主文档模板
│   ├── read_student_docx.py       # 从学员版 .docx 读素材（可选）
│   └── check_environment.py       # 环境检查（ready / partial）
└── skill-dependencies.json        # 依赖声明
```

## 与兄弟 Skill 的关系

本 Skill 是「网球教案」体系的一部分，与以下 Skill 共用同一个 Obsidian 项目目录和知识库，但**各自独立、不硬依赖对方**：

- `student-lesson-plan`（学员版教案）
- `feedback-router`（教练反馈分类路由）
- `tennis-knowledge-capture`（日常知识收集）

默认输出目录：`~/Documents/Obsidian/网球🎾教学/教学分析与改进`（`~` 表示你的用户主目录）。

> 本 Skill 面向**个人本地使用**：学员姓名、教案内容均只存于你本地的 Obsidian 库，不上传、不外发。


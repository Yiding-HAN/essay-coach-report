# Essay Coach Report

把学生手写作文照片转成一套 **A4 横向、1:1 复刻参考版式**的「作文批改 + 升格」报告，同时导出 Word、PDF、PNG。

一个 [WorkBuddy](https://www.workbuddy.cn/) Skill，也可以作为独立 Python 脚本使用。

## 效果预览

第一页：OCR 原文 / 升格文 / 逐段升格批注 / 升格说明

![升格页](docs/page-1-upgrade.png)

第二页：作文扫描件 + 红批注 / 60 分制评分 / 思路导图 / 总评 / 写作建议

![批改页](docs/page-2-correction.png)

## 能做什么

- 从两张手写作文照片中识别原文，生成**逐段升格文**与**逐段修改说明**
- 用红底白字分组的 `【评】/【改】` 批注定位每段的优点与病灶
- 按高考三维度打分（内容 20 + 表达 20 + 发展 20 = 60），生成思路导图
- 输出五维总评（审题立意 / 结构思路 / 论证分析 / 逻辑链条 / 语言表达）、亮点、不足
- 输出四段式写作建议：问题确诊 / 技法拆解 / 手把手改 / 自检清单
- 可选第三页：试卷原题页

## 目录结构

```
essay-coach-report/
├── SKILL.md                        # WorkBuddy 技能说明与工作流
├── references/
│   ├── golden-sample.md            # 参考报告两页逐字转录（文风基准）
│   ├── writing-style.md            # 各模块写作公式、术语库、自检清单
│   ├── layout-spec.md              # 1:1 版式规范
│   └── data-schema.md              # report_data.json 字段说明
├── assets/
│   ├── demo_data.json              # 已脱敏的示例数据
│   ├── demo_photo_1.png            # 示例作文照片（不含个人信息）
│   └── demo_photo_2.png
├── scripts/
│   └── render_report.py            # 渲染器：HTML → PNG / PDF / DOCX
└── docs/                           # 预览图
```

## 快速开始

### 1. 作为 WorkBuddy Skill 安装

把整个目录放到用户级技能目录，确保 `SKILL.md` 位于 `essay-coach-report/` 这一层：

```
Windows: C:\Users\<用户名>\.workbuddy\skills\essay-coach-report\
macOS/Linux: ~/.workbuddy/skills/essay-coach-report\
```

重启 WorkBuddy，在「设置 → 技能 → 已安装」中确认；对话里输入 `@skill:essay-coach-report` 或直接说「用作文批改升格技能处理这篇作文」。

运行时需要提供：**考试题目 + 2 张手写作文照片 + 学校/班级/姓名**。

### 2. 直接命令行渲染

```bash
python scripts/render_report.py \
  --data assets/demo_data.json \
  --out ./output \
  --name "作文批改升格报告"
```

可选参数：`--chrome "浏览器可执行文件"`、`--scale 2.75`（PNG 倍率）。

运行环境：**Python 3 标准库 + 本机 Chrome / Edge**，无需联网、无需 `pip install`。

输出：

```
output/
├── page_1.png / page_2.png / page_3.png   # 3088×2184，A4 横向比例
├── 作文批改升格报告.pdf                    # 真 A4 横向，文字可选可搜
├── 作文批改升格报告.docx                   # 整页图保真 + 可编辑文字版附录
└── report.html                            # 中间产物，便于复核
```

## 设计说明

- 参考扫描件为 3089×2180，正好是 A4 横向 297×210mm @264dpi，本项目的 PNG 输出按 2.75 倍率还原该尺度。
- PDF 通过 Chrome 的 `@page { size: A4 landscape; margin: 0 }` 直接打印，保留可选中文字。
- DOCX 用纯标准库写 OOXML：每页以整幅图嵌入保证 1:1 版式，末尾附「报告文字版（可编辑）」全文，便于二次编辑。
- 模板内置 JS 自动缩放，段落较长时自动收缩字号以避免溢出。

## 数据格式

所有内容由调用方（模型或人工）写进一个 UTF-8 JSON，字段见 [`references/data-schema.md`](references/data-schema.md)，写作规范见 [`references/writing-style.md`](references/writing-style.md)。渲染器只负责排版，不生成评语。

## 隐私

仓库内的示例姓名、学校、班级均已替换为虚构值，示例照片不含姓名等个人信息。**请勿把真实学生的作文照片、姓名、班级提交到公开仓库。** 使用时照片仅在本机由浏览器渲染，不上传任何服务。

## License

[MIT](LICENSE) © 2026 Essay Coach Report contributors

# Essay Coach Report

把学生作文扫描件转成一份 **A4 横向、1:1 复刻参考版式**的「作文批改 + 升格」报告 PDF。

它既是一个 [WorkBuddy](https://www.workbuddy.cn/) Skill，也可以作为独立 Python 脚本使用。只依赖 Python 3 标准库和本机 Chrome / Edge，无需联网、无需 `pip install`。

## 效果预览

第一页：OCR 原文 / 升格文 / 逐段升格批注 / 升格说明

![升格页](docs/page-1-upgrade.png)

第二页：作文扫描件 + 红批注 / 高考标准评分 / 思路导图 / 总评 / 写作建议

![批改页](docs/page-2-correction.png)

## 能做什么

- 从 1–2 张作文扫描件识别原文（1 张时自动沿中线切成左右两栏）
- 生成逐段升格文（850–1000 字）、逐段升格说明
- 用红底白字分组的 `【评】/【改】` 批注定位每段优点与病灶
- 按高考标准打分（内容 20 + 表达 20 + 发展 20 = 60），生成思路导图
- 输出五维总评（审题立意 / 结构思路 / 论证分析 / 逻辑链条 / 语言表达）、亮点、不足
- 输出四段式写作建议：问题确诊 / 技法拆解 / 手把手改 / 自检清单
- 可选第三页：试卷原题页

## 目录结构

```
essay-coach-report/
├── SKILL.md                        # WorkBuddy 技能说明与工作流
├── references/
│   ├── golden-sample.md            # 参考报告逐字转录（文风基准）
│   ├── writing-style.md            # 写作公式、拒绝模板化、自检清单
│   ├── scoring-rubric.md           # 高考作文 60 分制评分标准与分数锚点
│   ├── layout-spec.md              # 1:1 版式规范
│   └── data-schema.md              # report_data.json 字段说明
├── assets/
│   ├── demo_data.json              # 已脱敏示例数据
│   └── demo_photo_1.png / 2.png    # 无个人信息的占位图（请替换）
├── scripts/
│   ├── render_report.py            # 渲染器：JSON → PDF
│   └── ocr_tiles.py                # 扫描件放大分块，提升 OCR 准确率
└── docs/                           # README 预览图（已脱敏）
```

## 安装

### 作为 WorkBuddy Skill

把整个目录放到用户级技能目录：

```
C:\Users\<用户名>\.workbuddy\skills\essay-coach-report\
```

确保 `SKILL.md` 位于 `essay-coach-report/` 这一层（不要多套一层文件夹）。重启 WorkBuddy 后在「设置 → 技能 → 已安装」中确认出现即可。

### 作为 Codex Skill

Codex 使用相同的开放技能格式（`SKILL.md + scripts/ + references/ + assets/`），把整个目录放到：

```
用户级：~/.agents/skills/essay-coach-report/
项目级：<仓库>/.agents/skills/essay-coach-report/
```

重启 Codex 后，用 `/skills` 选择 `essay-coach-report`，或在提示词里输入 `$essay-coach-report` 显式调用；由于 `description` 已写明触发场景，也可以直接描述任务让它自动选择。

> `SKILL.md` 里提到的 `present_files`、工作日志等是 WorkBuddy 环境特有的工具/约定，在 Codex 中忽略即可，不影响核心流程（OCR → 生成 JSON → 渲染 PDF）。脚本本身与运行环境无关。

### 作为独立脚本

克隆仓库后直接调用：

```bash
python scripts/render_report.py \
  --data path/to/report_data.json \
  --out  ./output \
  --name "作文批改升格报告_姓名"
```

## 使用

需要准备：

| 输入 | 是否必填 |
|---|---|
| 作文考试题目（可附解析） | 必填 |
| 作文扫描件 1–2 张 | 必填 |
| 学校 / 班级 / 姓名 | 选填 |

扫描件先放大分块再识别，可显著提高潦草字迹的准确率：

```bash
python scripts/ocr_tiles.py --image scan.jpg --out ./tiles --rows 3
```

按 `references/data-schema.md` 写好 `report_data.json`，然后运行渲染脚本。脚本会校验升格文字数（汉字数 ≥ 800，不足直接报错），并输出唯一交付物：

```
output/
├── 作文批改升格报告_姓名.pdf    # A4 横向，文字可选可搜
└── report.html                  # 中间产物，便于复核
```

加 `--qa` 可额外输出一张整篇低分辨率预览图到 `_qa/`，仅用于核对版式，不作为交付物。

## 评分标准

按高考作文 60 分制（内容 20 + 表达 20 + 发展 20）。`references/scoring-rubric.md` 提供分数锚点表、扣分细则与常见误判提醒：日常高三习作若切题、结构完整、字数达标、素材充分，默认基准约 47 分，不因「重例轻析」这类常见瑕疵压到 46 以下。

## 赞助

如果这个项目对你有帮助，可以用微信扫码支持一下（纯自愿）：

![微信收款码](docs/wechat-pay-qr.jpg)

仓库右上角也会显示 **Sponsor this project** 按钮，点开同样可以看到收款码。

## 隐私

仓库内所有示例数据、占位图与预览图均已脱敏，不含真实姓名、学校、班级或学生作文扫描件。示例作文文本仅用于说明文风与评分方式。

**注意**：`docs/wechat-pay-qr.jpg` 是项目维护者的个人微信收款码，仅用于自愿赞助；请勿挪作他用。

## License

[MIT](LICENSE)

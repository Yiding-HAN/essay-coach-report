# 报告数据格式（report_data.json）

渲染脚本只认一个 UTF-8 JSON 文件。所有字符串为纯文本（支持中文标点），**不要写 HTML 标签**；脚本负责转义。
`<b>…</b>` 是唯一允许的轻量标记，用于给升格文关键句加下划线、给正文加粗强调（脚本会转成 `<span class="hl">`）。

```jsonc
{
  "meta": {
    "school": "示例中学",          // 学校
    "class": "高三1班",                // 班级
    "name": "示例同学",                   // 姓名
    "training": "【模拟训练】 [001] 高考作文模拟训练", // 左侧竖排边栏前半段
    "exam_title": "作文试题",           // 第三页标题
    "include_prompt": true,             // 是否输出「试题原题」附加页
    "title": "人生不凋零，绽放不止步"    // 学生自拟标题
  },
  "prompt": [                           // 试题原题，按段落分行
    "阅读下面的材料，根据要求写作。",
    "草木荣枯自有时序，一切绽放终将归于凋零。倘若盛放注定走向凋零，那么绽放的意义何在？",
    "以上材料引发了你怎样的联想和思考？请写一篇文章。",
    "要求：选准角度，确定立意，明确文体，自拟标题；不要套作，不得抄袭；不得泄露个人信息；不少于800字。"
  ],

  "photos": ["abs/path/photo1.jpg", "abs/path/photo2.jpg"],  // 两张作文照片，绝对路径

  // ── 第一页：升格页 ──
  "original": ["第1段全文", "第2段全文", "..."],   // OCR 原文，5 段左右
  "upgraded_title": "无惧凋零，以绽放超越终局",
  "upgraded": ["第1段全文", "..."],                 // 升格文，5–6 段
  "upgrade_notes": ["第1条批注", "..."],            // 与 upgraded 段数一致
  "upgrade_summary": "文章立意基本正确，但存在……",   // 升格说明，一段

  // ── 第二页：批改页 ──
  "annotations": [                                  // 红批注，按两张照片分组
    [
      { "label": "标题部分", "ping": "…", "gai": "…" },
      { "label": "开篇部分 第1段", "ping": "…", "gai": "…" }
    ],
    [
      { "label": "主体部分 第4段", "ping": "…", "gai": "…" },
      { "label": "结尾部分 第5段", "ping": "…", "gai": "…" }
    ]
  ],
  "score": {
    "total": 44, "content": 15, "expression": 15, "development": 14,
    "handwriting": "字迹基本清楚"
  },
  "mindmap": {
    "opening": "引用《周易》名言，提出人生虽终将凋零，但过程中的绽放赋予生命意义。",
    "layers": [
      "第1层：阐释「绽放」与「凋零」的辩证关系，引用史铁生比喻说明二者相互成就。",
      "第2层：以钟扬为例论证「不惧凋零方能绽放」，强调行动勇气对生命价值的塑造。",
      "第3层：结合良渚遗址呼吁青年在时代浪潮中坚持绽放，赋予传统文明当代意义。"
    ],
    "ending": "以时间流变隐喻呼应开头，重申不惧凋零、勇于绽放的核心主张。"
  },
  "review": [                                       // 顺序固定，5 条
    { "tag": "审题立意", "text": "比较符合题意，见解尚浅……" },
    { "tag": "结构思路", "text": "…" },
    { "tag": "论证分析", "text": "…" },
    { "tag": "逻辑链条", "text": "…" },
    { "tag": "语言表达", "text": "…" }
  ],
  "highlight": "基本把握题旨与命意",
  "weaknesses": ["例子堆砌，分析缺位", "逻辑推演有跳跃"],
  "suggestions": [                                  // 顺序固定，4 条
    { "tag": "问题确诊", "text": "…" },
    { "tag": "技法拆解", "text": "…" },
    { "tag": "手把手改", "text": "…" },
    { "tag": "自检清单", "text": "…" }
  ]
}
```

## 字段约束

| 字段 | 约束 |
|---|---|
| `photos` | 必须 2 个存在的本地绝对路径（jpg/png/webp）；脚本会转成 `file:///` URI |
| `original` / `upgraded` / `upgrade_notes` | 数组；`upgrade_notes.length === upgraded.length` |
| `annotations` | 长度 2 的二维数组，分别对应两张照片；每项含 `label`/`ping`/`gai` |
| `score.total` | `content + expression + development`，三项各 0–20 |
| `review` | 恰好 5 条，tag 顺序固定 |
| `suggestions` | 恰好 4 条，tag 顺序固定 |
| `mindmap.layers` | 2–3 条 |

## 输出目录

```
<out_dir>/
├── 作文批改升格报告_<姓名>.png        # 每页一张（page_1.png / page_2.png / page_3.png 也同时保留）
├── 作文批改升格报告_<姓名>.pdf
├── 作文批改升格报告_<姓名>.docx
└── report.html                       # 中间产物，可用于复核/微调
```

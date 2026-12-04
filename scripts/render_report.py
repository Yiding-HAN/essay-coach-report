#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
作文批改 + 升格报告渲染器（A4 横向，1:1 复刻参考版式）

依赖：Python 3 标准库 + 本机 Chrome / Edge。无需联网、无需第三方包。

用法：
  python render_report.py --data report_data.json --out ./output --name 作文批改升格报告_姓名
可选：
  --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
  --scale 2.75          PNG 输出倍率（默认 2.75 → 约 3088x2184）
"""

import argparse
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def esc(s):
    return html.escape(str(s), quote=False)


def rich(s):
    """允许 <b>...</b> 作为强调标记，其余内容一律转义。"""
    s = str(s).replace('<b>', '\x01').replace('</b>', '\x02')
    s = html.escape(s, quote=False)
    return s.replace('\x01', '<span class="hl">').replace('\x02', '</span>')


def plain(s):
    return re.sub(r'</?b>', '', str(s))


def file_uri(p):
    return Path(p).resolve().as_uri()


def find_chrome(explicit=None):
    candidates = [
        explicit,
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        shutil.which('chrome'), shutil.which('msedge'),
        shutil.which('google-chrome'), shutil.which('chromium'),
        '/usr/bin/google-chrome', '/usr/bin/chromium',
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    raise RuntimeError('未找到 Chrome / Edge，请用 --chrome 指定可执行文件路径')


def png_size(path):
    with open(path, 'rb') as f:
        d = f.read(24)
    return struct.unpack('>II', d[16:24])


# ---------------------------------------------------------------- CSS

CSS = r'''
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
html, body { margin:0; padding:0; background:#fff; }
body { font-family:"KaiTi","STKaiti","simkai","SimSun",serif; color:#111; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.page { position:relative; width:297mm; height:210mm; margin:0; padding:0; background:#fff; overflow:hidden; break-after:page; page-break-after:always; }
.page:last-child { break-after:auto; page-break-after:auto; }
@media screen { body { width:297mm; } .page { outline:1px solid #e3e8f2; } }
.hl { text-decoration:underline; text-underline-offset:2px; font-weight:600; }
.blue { color:#0a76e8; }
.red { color:#d81e06; }
.yh { font-family:"Microsoft YaHei","msyh",sans-serif; }

/* ---------- 第一页：升格页 ---------- */
.p1 .frame { position:absolute; inset:8px 10px; border:1px dashed #c3cde4; pointer-events:none; }
.namepill { position:absolute; left:16px; top:12px; width:214px; height:34px; display:flex; align-items:center;
  background:linear-gradient(100deg,#0068e0 0%,#0079ea 52%,#3ec8f4 52%,#63d6f7 100%);
  border-radius:5px 20px 20px 5px; color:#fff; overflow:hidden; }
.namepill b { width:112px; text-align:center; font:bold 17px "Microsoft YaHei",sans-serif; letter-spacing:2px; }
.namepill span { flex:1; text-align:center; font:bold 16px "Microsoft YaHei",sans-serif; color:#0a3f88; letter-spacing:1px; }
.hdrule { position:absolute; left:16px; right:16px; top:47px; border-top:1px dashed #8a99d8; }
.hdsmall { position:absolute; left:238px; top:22px; width:108px; font-size:11px; color:#5b6b8c; white-space:nowrap; overflow:hidden; }
.tag { position:absolute; top:12px; height:31px; display:flex; align-items:center; justify-content:center;
  color:#fff; font:bold 16px "Microsoft YaHei",sans-serif; letter-spacing:3px; padding-left:12px; }
.tag.chev { clip-path:polygon(13px 0,100% 0,100% 100%,13px 100%,0 50%); }
.tag-orange { left:31.5%; width:92px; background:#f47b20; }
.tag-green  { left:67.5%; width:96px; background:#00b89c; }
.tag-blue   { left:76.6%; width:160px; height:29px; background:#33b8f2; border-radius:4px; font-size:15px; letter-spacing:1px; }
.tag-blue:after { content:""; position:absolute; left:50%; bottom:-7px; margin-left:-6px;
  border-left:6px solid transparent; border-right:6px solid transparent; border-top:7px solid #33b8f2; }

.cols { position:absolute; left:16px; right:16px; top:54px; bottom:126px; display:flex; gap:9px; }
.col { position:relative; overflow:hidden; border-left:1px dotted #b8c3dc; padding-left:4px; }
.col-l { flex:0 0 39.4%; border-left:none; }
.col-m { flex:0 0 36.3%; }
.col-r { flex:1; }
.fit-inner { width:100%; }
.col-l .para { position:relative; padding-left:25px; margin:0 0 9px 0; font-size:12.4px; line-height:1.62;
  text-indent:2em; font-family:"SimSun","STSong","STSONG",serif; font-weight:600; }
.col-m .para { position:relative; padding-left:23px; margin:0 0 8px 0; font-size:12.1px; line-height:1.66;
  text-indent:2em; font-family:"SimSun","STSong","STSONG",serif; }
.col-m h2 { margin:0 0 8px 0; text-align:center; font:bold 15.5px "Microsoft YaHei",sans-serif; letter-spacing:1px; }
.num { position:absolute; left:0; top:3px; display:flex; align-items:center; justify-content:center;
  font:bold 11.5px "Microsoft YaHei",sans-serif; color:#fff; }
.num-o { width:18px; height:18px; background:#f5871f; border-radius:50% 50% 50% 5px; }
.num-g { width:16px; height:16px; background:#00b89c; border-radius:3px; font-size:10.5px; }
.note { position:relative; padding:4px 4px 7px 25px; margin:0 0 3px 0; border-bottom:1px solid #dfe6f2;
  color:#d81e06; font-size:11.9px; line-height:1.52; }
.note .num-r { width:18px; height:18px; background:#e02020; border-radius:4px; top:5px; }
.note:after { content:""; position:absolute; right:2px; bottom:1px; width:17px; height:9px;
  background:linear-gradient(120deg,transparent 48%,#9adcf2 50%); border-radius:0 0 0 9px; opacity:.85; }
.ubar { position:absolute; left:16px; right:16px; bottom:12px; height:106px; border:1px solid #f3c9c4;
  background:#fff8f7; display:flex; align-items:flex-start; gap:11px; padding:11px 13px; overflow:hidden; }
.ubar .lab { flex:none; background:#e5352b; color:#fff; border-radius:999px; padding:5px 11px;
  font:bold 13px "Microsoft YaHei",sans-serif; letter-spacing:1px; }
.ubar .txt { flex:1; color:#d81e06; font-size:12.3px; line-height:1.65; }

/* ---------- 第二页：批改页 ---------- */
.p2 .side { position:absolute; left:0; top:0; bottom:0; width:34px; writing-mode:vertical-rl;
  text-orientation:mixed; color:#0a76e8; font:bold 12px "Microsoft YaHei",sans-serif; letter-spacing:0;
  padding:12px 0; text-align:start; white-space:nowrap; }
.p2 .side small { font-size:9px; color:#5aa9e6; letter-spacing:0; }
.upper { position:absolute; left:38px; right:12px; top:12px; height:494px; display:flex; gap:6px; }
.half { flex:1; display:flex; gap:0; border:1px solid #cfcfcf; overflow:hidden; }
.photo { flex:0 0 67%; overflow:hidden; background:#fff; border-right:1px dashed #a0a0a0; }
.photo img { width:100%; height:100%; object-fit:contain; display:block; filter:grayscale(.08) contrast(1.06); }
.ann { flex:1; overflow:hidden; padding:5px 4px; }
.ann .grp { margin:0 0 7px 0; }
.ann .lab { display:inline-block; background:#e2231a; color:#fff; font:bold 11.5px "Microsoft YaHei",sans-serif;
  padding:2px 5px; margin:0 0 3px 0; }
.ann p { margin:0 0 2px 0; color:#d81e06; font-size:10.9px; line-height:1.35; text-align:justify; }
.ann p b { font-weight:700; }
.lower { position:absolute; left:38px; right:12px; top:512px; bottom:12px; display:flex;
  border-top:1px dashed #444; }
.lcol { width:29.5%; padding:8px 9px 6px 6px; border-right:1px dotted #aab6d4; overflow:hidden; }
.mcol { width:32.5%; padding:8px 9px 6px 11px; border-right:1px dotted #aab6d4; overflow:hidden; }
.rcol { flex:1; padding:8px 6px 6px 12px; overflow:hidden; }
.scoreline { white-space:nowrap; margin-bottom:5px; }
.scoreline .st { font:bold 19px "Microsoft YaHei",sans-serif; color:#0a76e8; }
.scoreline .sn { font:bold 24px "Microsoft YaHei",sans-serif; color:#e02020; margin-left:3px; }
.scoreline .ss { font:bold 12px "Microsoft YaHei",sans-serif; color:#0a76e8; margin-left:7px; letter-spacing:.5px; }
.scoreline .sh { font:bold 11.5px "Microsoft YaHei",sans-serif; color:#e02020; margin-left:6px; }
.map { position:relative; width:100%; height:170px; margin-top:2px; }
.map svg { position:absolute; left:0; top:0; width:100%; height:100%; }
.mnode { position:absolute; border:1px solid #333; background:#fff; padding:2px 4px; font-size:10.4px;
  line-height:1.25; font-family:"SimSun","STSong",serif; }
.mtag { position:absolute; border:1px solid #333; background:#fff; padding:2px 1px; font-size:9.5px;
  font-family:"Microsoft YaHei",sans-serif; text-align:center; }
.sect-title { font:bold 19px "Microsoft YaHei",sans-serif; color:#0a76e8; margin:0 0 5px 0; letter-spacing:1px; }
.item { color:#d81e06; font-size:11.7px; line-height:1.48; margin:0 0 3px 0; text-align:justify; }
.item b { font-weight:700; }
.pills { margin-top:7px; }
.prow { display:flex; align-items:center; gap:6px; margin-bottom:5px; }
.prow .k { font:bold 13px "Microsoft YaHei",sans-serif; color:#111; flex:none; }
.pill { display:inline-block; color:#fff; border-radius:6px; padding:4px 9px; font:bold 11.8px "Microsoft YaHei",sans-serif; }
.pill.red { background:#e5352b; } .pill.blue { background:#1878ee; }

/* ---------- 第三页：试题原题 ---------- */
.p3 .wrap { position:absolute; left:26mm; right:26mm; top:24mm; bottom:22mm; background:#f4f4f4; padding:26px 32px; }
.p3 .quote { font:bold 96px Georgia,serif; color:#c9c9c9; line-height:.7; margin-bottom:16px; }
.p3 h1 { font:bold 22px "Microsoft YaHei",sans-serif; color:#0a76e8; margin:0 0 20px 0; }
.p3 p { font-size:19px; line-height:2.05; color:#3c3c3c; margin:0 0 16px 0; font-family:"Microsoft YaHei",sans-serif; }
.p3 .meta { position:absolute; right:32px; top:16px; font-size:13px; color:#888; }
'''

JS = r'''
<script>
function fitAll(){
  document.querySelectorAll('.fit').forEach(function(box){
    var inner = box.querySelector('.fit-inner');
    if(!inner) return;
    var z = 1.0;
    inner.style.zoom = '1'; inner.style.width = '100%';
    for (var i=0; i<70; i++){
      if (box.scrollHeight <= box.clientHeight + 2) break;
      z -= 0.012;
      inner.style.zoom = z.toFixed(3);
      inner.style.width = (100/z).toFixed(2) + '%';
    }
  });
}
window.addEventListener('load', fitAll);
fitAll();
</script>
'''


# ---------------------------------------------------------------- page builders

def page1(d):
    meta = d['meta']
    def paras(items, cls, numcls):
        out = []
        for i, t in enumerate(items, 1):
            out.append(f'<p class="para"><span class="num {numcls}">{i}</span>{rich(t)}</p>')
        return '\n'.join(out)

    notes = '\n'.join(
        f'<div class="note"><span class="num num-r">{i}</span>{rich(t)}</div>'
        for i, t in enumerate(d['upgrade_notes'], 1))

    return f'''<div class="page p1">
<div class="frame"></div>
<div class="namepill yh"><b>{esc(meta.get('name',''))}</b><span>{esc(meta.get('class',''))}</span></div>
<div class="hdsmall">{esc(meta.get('school',''))}</div>
<div class="hdrule"></div>
<div class="tag chev tag-orange yh">原文</div>
<div class="tag chev tag-green yh">升格文</div>
<div class="tag tag-blue yh">段落升格批注</div>
<div class="cols">
  <div class="col col-l fit"><div class="fit-inner">{paras(d['original'],'col-l','num-o')}</div></div>
  <div class="col col-m fit"><div class="fit-inner"><h2>{esc(d['upgraded_title'])}</h2>{paras(d['upgraded'],'col-m','num-g')}</div></div>
  <div class="col col-r fit"><div class="fit-inner">{notes}</div></div>
</div>
<div class="ubar"><span class="lab yh">升格说明</span><div class="txt">{rich(d['upgrade_summary'])}</div></div>
</div>'''


def mindmap_html(mm):
    layers = mm.get('layers', [])
    # 固定 5 个右侧说明框：开头 / n 层 / 结尾
    boxes = [mm.get('opening', '')] + list(layers) + [mm.get('ending', '')]
    n = len(boxes)
    top0, step = 2, 33
    h = 30
    ys = [top0 + i * step for i in range(n)]
    left_tags = [('开头', ys[0]), ('中心论点', ys[1] if n > 1 else 0),
                 ('主体', ys[2] if n > 2 else ys[1] if n > 1 else 0),
                 ('结尾', ys[-1])]
    lines = [f'<line x1="49" y1="{ys[0]+10}" x2="49" y2="{ys[-1]+10}" stroke="#333" stroke-width="0.7"/>']
    for y in ys:
        lines.append(f'<line x1="49" y1="{y+10}" x2="62" y2="{y+10}" stroke="#333" stroke-width="0.7"/>')
    svg = '<svg viewBox="0 0 300 170" preserveAspectRatio="none">' + ''.join(lines) + '</svg>'
    tags = ''.join(
        f'<div class="mtag" style="left:2px;top:{ly}px;width:45px;">{esc(lab)}</div>'
        for lab, ly in left_tags)
    cards = ''.join(
        f'<div class="mnode" style="left:63px;top:{y}px;right:0;height:{h}px;">{esc(t)}</div>'
        for y, t in zip(ys, boxes))
    return f'<div class="map">{svg}{tags}{cards}</div>'


def annotations_html(groups):
    out = []
    for g in groups:
        out.append('<div class="grp">')
        out.append(f'<div class="lab">{esc(g["label"])}</div>')
        out.append(f'<p><b>【评】</b>{rich(g["ping"])}</p>')
        out.append(f'<p><b>【改】</b>{rich(g["gai"])}</p>')
        out.append('</div>')
    return '\n'.join(out)


def page2(d):
    meta, sc = d['meta'], d['score']
    photos = d['_photos']
    ann = d['annotations']
    halves = []
    for i in range(2):
        halves.append(f'''<div class="half">
  <div class="photo"><img src="{file_uri(photos[i])}" alt="作文照片{i+1}"></div>
  <div class="ann fit"><div class="fit-inner">{annotations_html(ann[i] if i < len(ann) else [])}</div></div>
</div>''')
    review = '\n'.join(
        f'<p class="item"><b>【{esc(r["tag"])}】</b>{rich(r["text"])}</p>' for r in d['review'])
    sugg = '\n'.join(
        f'<p class="item"><b>【{esc(s["tag"])}】</b>{rich(s["text"])}</p>' for s in d['suggestions'])
    pills = ''.join(f'<span class="pill blue">{esc(w)}</span>' for w in d['weaknesses'])
    return f'''<div class="page p2">
<div class="side">{esc(meta.get('training',''))} {esc(meta.get('school',''))} {esc(meta.get('class',''))} {esc(meta.get('name',''))} <small>人工智能生成</small></div>
<div class="upper">{''.join(halves)}</div>
<div class="lower">
  <div class="lcol fit"><div class="fit-inner">
    <div class="scoreline"><span class="st">总分:</span><span class="sn">{sc['total']}</span>
      <span class="ss">内容 {sc['content']} 表达 {sc['expression']} 发展 {sc['development']}</span>
      <span class="sh">{esc(sc.get('handwriting',''))}</span></div>
    {mindmap_html(d['mindmap'])}
  </div></div>
  <div class="mcol fit"><div class="fit-inner">
    <div class="sect-title">总评:</div>
    {review}
    <div class="pills">
      <div class="prow"><span class="k">亮点</span><span class="pill red">{esc(d['highlight'])}</span></div>
      <div class="prow"><span class="k">不足</span>{pills}</div>
    </div>
  </div></div>
  <div class="rcol fit"><div class="fit-inner">
    <div class="sect-title">写作建议:</div>
    {sugg}
  </div></div>
</div>
</div>'''


def page3(d):
    meta = d['meta']
    ps = '\n'.join(f'<p>{esc(p)}</p>' for p in d.get('prompt', []))
    return f'''<div class="page p3"><div class="wrap">
<div class="meta">{esc(meta.get('school',''))} · {esc(meta.get('class',''))} · {esc(meta.get('name',''))}</div>
<div class="quote">&ldquo;</div>
<h1>{esc(meta.get('exam_title','作文试题'))}</h1>
{ps}
</div></div>'''


def build_html(d, pages_only=False, idx=None):
    all_pages = [page1(d), page2(d)]
    if d['meta'].get('include_prompt', True) and d.get('prompt'):
        all_pages.append(page3(d))
    if idx is not None:
        body = all_pages[idx]
    else:
        body = '\n'.join(all_pages)
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<title>作文批改升格报告</title><style>' + CSS + '</style></head><body>'
            + body + JS + '</body></html>')


# ---------------------------------------------------------------- DOCX (stdlib OOXML)

CT = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''

RELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''

STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="SimSun" w:eastAsia="SimSun" w:hAnsi="SimSun"/><w:sz w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
</w:styles>'''

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')

# 略小于整页（约 99.5%），避免 Word 因段落标记把整页图挤到下一页
CX, CY = 10639000, 7518000  # A4 横向整页，EMU


def image_paragraph(rid, idx):
    return f'''<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>
<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">
<wp:extent cx="{CX}" cy="{CY}"/><wp:docPr id="{idx}" name="报告第{idx}页"/>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="page{idx}.png"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{CX}" cy="{CY}"/></a:xfrm>
<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>
</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'''


def text_paragraph(text, bold=False, size=21):
    b = '<w:b/>' if bold else ''
    return (f'<w:p><w:pPr><w:spacing w:before="60" w:after="60" w:line="300" w:lineRule="auto"/></w:pPr>'
            f'<w:r><w:rPr><w:rFonts w:ascii="SimSun" w:eastAsia="SimSun" w:hAnsi="SimSun"/>{b}<w:sz w:val="{size}"/></w:rPr>'
            f'<w:t xml:space="preserve">{xml_escape(text)}</w:t></w:r></w:p>')


def appendix_paragraphs(d):
    out = [('报告文字版（可编辑）', True, 32)]
    m = d['meta']
    out.append((f"学校：{m.get('school','')}　班级：{m.get('class','')}　姓名：{m.get('name','')}　自拟标题：《{m.get('title','')}》", False, 21))
    out.append(('【试题原题】', True, 24))
    out += [(p, False, 21) for p in d.get('prompt', [])]
    out.append(('【一、OCR 原文】', True, 24))
    out += [(f'{i}. {plain(t)}', False, 21) for i, t in enumerate(d['original'], 1)]
    out.append(('【二、升格文】', True, 24))
    out.append((d['upgraded_title'], True, 24))
    out += [(f'{i}. {plain(t)}', False, 21) for i, t in enumerate(d['upgraded'], 1)]
    out.append(('【三、段落升格批注】', True, 24))
    out += [(f'{i}. {plain(t)}', False, 21) for i, t in enumerate(d['upgrade_notes'], 1)]
    out.append(('【四、升格说明】', True, 24))
    out.append((plain(d['upgrade_summary']), False, 21))
    out.append(('【五、红色批注】', True, 24))
    for gi, g in enumerate(d['annotations'], 1):
        out.append((f'— 照片 {gi} —', True, 21))
        for a in g:
            out.append((f"{a['label']}：【评】{plain(a['ping'])}", False, 21))
            out.append((f"{a['label']}：【改】{plain(a['gai'])}", False, 21))
    s = d['score']
    out.append(('【六、评分与思路导图】', True, 24))
    out.append((f"总分 {s['total']} / 60　内容 {s['content']}　表达 {s['expression']}　发展 {s['development']}　{s.get('handwriting','')}", False, 21))
    mm = d['mindmap']
    out.append(('开头：' + plain(mm['opening']), False, 21))
    out += [(plain(x), False, 21) for x in mm['layers']]
    out.append(('结尾：' + plain(mm['ending']), False, 21))
    out.append(('【七、总评】', True, 24))
    out += [(f"【{r['tag']}】{plain(r['text'])}", False, 21) for r in d['review']]
    out.append(('亮点：' + plain(d['highlight']), False, 21))
    out.append(('不足：' + '；'.join(plain(x) for x in d['weaknesses']), False, 21))
    out.append(('【八、写作建议】', True, 24))
    out += [(f"【{x['tag']}】{plain(x['text'])}", False, 21) for x in d['suggestions']]
    return ''.join(text_paragraph(t, b, s) for t, b, s in out)


def write_docx(path, png_paths, d):
    n = len(png_paths)
    doc_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>']
    for i in range(n):
        doc_rels.append(f'<Relationship Id="rId{i+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/page{i+1}.png"/>')
    doc_rels.append('</Relationships>')

    body = []
    for i in range(n):
        body.append(image_paragraph(f'rId{i+2}', i + 1))
        if i < n - 1:
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    body.append(appendix_paragraphs(d))
    body.append('<w:sectPr><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/>'
                '<w:pgMar w:top="0" w:right="0" w:bottom="0" w:left="0" w:header="0" w:footer="0" w:gutter="0"/>'
                '</w:sectPr>')

    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<w:document {NS}><w:body>' + ''.join(body) + '</w:body></w:document>')
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:title>作文批改升格报告 - {xml_escape(d["meta"].get("name",""))}</dc:title>'
            '<dc:creator>AI 作文批改</dc:creator></cp:coreProperties>')
    app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
           '<Application>WorkBuddy Essay Coach</Application></Properties>')

    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', CT)
        z.writestr('_rels/.rels', RELS)
        z.writestr('word/document.xml', document)
        z.writestr('word/styles.xml', STYLES)
        z.writestr('word/_rels/document.xml.rels', ''.join(doc_rels))
        z.writestr('docProps/core.xml', core)
        z.writestr('docProps/app.xml', app)
        for i, p in enumerate(png_paths, 1):
            z.write(p, f'word/media/page{i}.png')


# ---------------------------------------------------------------- main

def run_chrome(chrome, args, timeout=120):
    cmd = [chrome, '--headless=new', '--disable-gpu', '--no-first-run',
           '--disable-extensions', '--allow-file-access-from-files',
           '--hide-scrollbars'] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       encoding='utf-8', errors='replace')
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--name', default='作文批改升格报告')
    ap.add_argument('--chrome', default=None)
    ap.add_argument('--scale', type=float, default=2.75)
    a = ap.parse_args()

    data_path = Path(a.data).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    d = json.loads(data_path.read_text(encoding='utf-8'))

    # 校验
    for k in ['meta', 'original', 'upgraded', 'upgrade_notes', 'upgrade_summary',
              'annotations', 'score', 'mindmap', 'review', 'highlight',
              'weaknesses', 'suggestions', 'photos']:
        if k not in d:
            raise ValueError(f'缺少字段: {k}')
    if len(d['upgrade_notes']) != len(d['upgraded']):
        raise ValueError('upgrade_notes 条数必须等于 upgraded 段数')
    if len(d['review']) != 5 or len(d['suggestions']) != 4:
        raise ValueError('review 需 5 条、suggestions 需 4 条')

    assets = Path(__file__).resolve().parent.parent / 'assets'
    photos = []
    for i, p in enumerate(d['photos']):
        if p == '__PHOTO1__':
            p = str(assets / 'demo_photo_1.png')
        elif p == '__PHOTO2__':
            p = str(assets / 'demo_photo_2.png')
        if not Path(p).is_file():
            raise FileNotFoundError(f'作文照片不存在: {p}')
        photos.append(p)
    if len(photos) == 1:
        photos.append(photos[0])
    d['_photos'] = photos[:2]

    chrome = find_chrome(a.chrome)
    pages = 3 if (d['meta'].get('include_prompt', True) and d.get('prompt')) else 2

    with tempfile.TemporaryDirectory(prefix='essay_render_') as td:
        td = Path(td)
        # 完整 HTML（PDF 用 + 留档）
        full = out / 'report.html'
        full.write_text(build_html(d), encoding='utf-8')

        # 每页单独 HTML → PNG
        pngs = []
        for i in range(pages):
            ph = td / f'page_{i+1}.html'
            ph.write_text(build_html(d, idx=i), encoding='utf-8')
            target = out / f'page_{i+1}.png'
            run_chrome(chrome, [
                f'--user-data-dir={td / ("profile" + str(i))}',
                f'--force-device-scale-factor={a.scale}',
                '--window-size=1123,794',
                '--virtual-time-budget=5000',
                f'--screenshot={target}',
                ph.as_uri(),
            ])
            if not target.is_file():
                raise RuntimeError(f'第 {i+1} 页 PNG 生成失败')
            pngs.append(str(target))
            print(f'PNG  page_{i+1}.png  {png_size(target)[0]}x{png_size(target)[1]}')

        # PDF
        pdf = out / f'{a.name}.pdf'
        run_chrome(chrome, [
            f'--user-data-dir={td / "profile_pdf"}',
            '--no-pdf-header-footer',
            '--virtual-time-budget=5000',
            f'--print-to-pdf={pdf}',
            full.as_uri(),
        ])
        if not pdf.is_file():
            raise RuntimeError('PDF 生成失败')
        print(f'PDF  {pdf.name}  {pdf.stat().st_size} bytes')

        # DOCX
        docx = out / f'{a.name}.docx'
        write_docx(docx, pngs, d)
        print(f'DOCX {docx.name}  {docx.stat().st_size} bytes')

    print('\n输出目录:', out)
    print('PNG 页面:', ', '.join(Path(p).name for p in pngs))
    return 0


if __name__ == '__main__':
    sys.exit(main())

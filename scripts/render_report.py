#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
作文批改 + 升格报告渲染器（A4 横向，1:1 复刻参考版式）

依赖：Python 3 标准库 + 本机 Chrome / Edge。无需联网、无需第三方包。

用法：
  python render_report.py --data report_data.json --out ./output --name 作文批改升格报告_姓名

只产出 PDF（真 A4 横向，文字可选可搜）。可选：
  --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
  --qa            额外渲染一张低分辨率整篇预览 PNG 到 <out>/_qa/ 供人工核对版式（不作为交付物）
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------- utilities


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


def count_cn(s):
    """统计汉字数（不含标点空白），用于字数校验。"""
    return len(re.findall(r'[\u4e00-\u9fff]', plain(s)))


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


# ---------------------------------------------------------------- CSS

CSS = r'''
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
html, body { margin:0; padding:0; background:#fff; }
body { font-family:"KaiTi","STKaiti","simkai","SimSun",serif; color:#111;
  -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.page { position:relative; width:297mm; height:210mm; margin:0; padding:0; background:#fff;
  overflow:hidden; break-after:page; page-break-after:always; }
.page:last-child { break-after:auto; page-break-after:auto; }
.hl { text-decoration:underline; text-underline-offset:2px; font-weight:600; }
.yh { font-family:"Microsoft YaHei","msyh",sans-serif; }
.fit { overflow:hidden; }
.fit-inner { width:100%; transform-origin:top left; }

/* ---------- 第一页：升格页 ---------- */
.p1 .frame { position:absolute; inset:8px 10px; border:1px dashed #c3cde4; pointer-events:none; }
.namepill { position:absolute; left:16px; top:12px; height:34px; display:flex; align-items:center;
  background:linear-gradient(100deg,#0068e0 0%,#0079ea 52%,#3ec8f4 52%,#63d6f7 100%);
  border-radius:5px 20px 20px 5px; color:#fff; overflow:hidden; }
.namepill b { min-width:104px; padding:0 10px; text-align:center; font:bold 17px "Microsoft YaHei",sans-serif; letter-spacing:2px; }
.namepill span { min-width:96px; padding:0 12px 0 8px; text-align:center; font:bold 16px "Microsoft YaHei",sans-serif; color:#0a3f88; }
.hdrule { position:absolute; left:16px; right:16px; top:47px; border-top:1px dashed #8a99d8; }
.hdsmall { position:absolute; left:250px; top:22px; font-size:11px; color:#5b6b8c; white-space:nowrap; }
.tag { position:absolute; top:12px; height:31px; display:flex; align-items:center; justify-content:center;
  color:#fff; font:bold 16px "Microsoft YaHei",sans-serif; letter-spacing:3px; padding-left:12px; }
.tag.chev { clip-path:polygon(13px 0,100% 0,100% 100%,13px 100%,0 50%); }
.tag-orange { left:31.5%; width:92px; background:#f47b20; }
.tag-green  { left:67.5%; width:96px; background:#00b89c; }
.tag-blue   { left:76.6%; width:160px; height:29px; background:#33b8f2; border-radius:4px; font-size:15px; letter-spacing:1px; }
.tag-blue:after { content:""; position:absolute; left:50%; bottom:-7px; margin-left:-6px;
  border-left:6px solid transparent; border-right:6px solid transparent; border-top:7px solid #33b8f2; }

.cols { position:absolute; left:16px; right:16px; top:54px; bottom:126px; display:flex; gap:9px; }
.col { position:relative; min-width:0; border-left:1px dotted #b8c3dc; padding-left:4px; }
.col-l { flex:0 0 39.4%; border-left:none; }
.col-m { flex:0 0 36.3%; }
.col-r { flex:1; }
.col-l .para { position:relative; padding-left:25px; margin:0 0 9px 0; font-size:12.2px; line-height:1.6;
  text-indent:2em; font-family:"SimSun","STSong","STSONG",serif; font-weight:600; }
.col-m .para { position:relative; padding-left:23px; margin:0 0 8px 0; font-size:11.9px; line-height:1.62;
  text-indent:2em; font-family:"SimSun","STSong","STSONG",serif; }
.col-m h2 { margin:0 0 8px 0; text-align:center; font:bold 15.5px "Microsoft YaHei",sans-serif; letter-spacing:1px; }
.num { position:absolute; left:0; top:3px; display:flex; align-items:center; justify-content:center;
  font:bold 11.5px "Microsoft YaHei",sans-serif; color:#fff; }
.num-o { width:18px; height:18px; background:#f5871f; border-radius:50% 50% 50% 5px; }
.num-g { width:16px; height:16px; background:#00b89c; border-radius:3px; font-size:10.5px; }
.note { position:relative; padding:4px 4px 7px 25px; margin:0 0 3px 0; border-bottom:1px solid #dfe6f2;
  color:#d81e06; font-size:11.6px; line-height:1.5; }
.note .num-r { width:18px; height:18px; background:#e02020; border-radius:4px; top:5px; }
.note:after { content:""; position:absolute; right:2px; bottom:1px; width:17px; height:9px;
  background:linear-gradient(120deg,transparent 48%,#9adcf2 50%); border-radius:0 0 0 9px; opacity:.85; }
.ubar { position:absolute; left:16px; right:16px; bottom:12px; height:106px; border:1px solid #f3c9c4;
  background:#fff8f7; display:flex; align-items:flex-start; gap:11px; padding:11px 13px; overflow:hidden; }
.ubar .lab { flex:none; background:#e5352b; color:#fff; border-radius:999px; padding:5px 11px;
  font:bold 13px "Microsoft YaHei",sans-serif; letter-spacing:1px; }
.ubar .txt { flex:1; min-width:0; color:#d81e06; font-size:12px; line-height:1.62; }

/* ---------- 第二页：批改页 ---------- */
.p2 .side { position:absolute; left:0; top:0; bottom:0; width:34px; writing-mode:vertical-rl;
  text-orientation:mixed; color:#0a76e8; font:bold 12px "Microsoft YaHei",sans-serif; letter-spacing:0;
  padding:12px 0; text-align:start; white-space:nowrap; }
.p2 .side small { font-size:9px; color:#5aa9e6; }
.upper { position:absolute; left:38px; right:12px; top:12px; height:494px; display:flex; gap:6px; }
.half { flex:1; min-width:0; display:flex; border:1px solid #cfcfcf; overflow:hidden; }
.photo { flex:0 0 67%; min-width:0; overflow:hidden; background:#fff; border-right:1px dashed #a0a0a0; }
.photo img { width:100%; height:100%; object-fit:contain; display:block; filter:grayscale(.1) contrast(1.08); }
.photo .split { width:100%; height:100%; background-repeat:no-repeat; background-position:left top; }
.ann { flex:1; min-width:0; padding:5px 4px; }
.ann .grp { margin:0 0 7px 0; }
.ann .lab { display:inline-block; background:#e2231a; color:#fff; font:bold 11.5px "Microsoft YaHei",sans-serif;
  padding:2px 5px; margin:0 0 3px 0; }
.ann p { margin:0 0 2px 0; color:#d81e06; font-size:10.8px; line-height:1.35; text-align:justify; }
.ann p b { font-weight:700; }
.lower { position:absolute; left:38px; right:12px; top:512px; bottom:12px; display:flex;
  border-top:1px dashed #444; }
.lcol { width:29.5%; min-width:0; padding:8px 9px 6px 6px; border-right:1px dotted #aab6d4; }
.mcol { width:32.5%; min-width:0; padding:8px 9px 6px 11px; border-right:1px dotted #aab6d4; }
.rcol { flex:1; min-width:0; padding:8px 6px 6px 12px; }
.scoreline { white-space:nowrap; margin-bottom:5px; }
.scoreline .st { font:bold 19px "Microsoft YaHei",sans-serif; color:#0a76e8; }
.scoreline .sn { font:bold 24px "Microsoft YaHei",sans-serif; color:#e02020; margin-left:3px; }
.scoreline .ss { font:bold 12px "Microsoft YaHei",sans-serif; color:#0a76e8; margin-left:7px; letter-spacing:.5px; }
.scoreline .sh { font:bold 11.5px "Microsoft YaHei",sans-serif; color:#e02020; margin-left:6px; }
.sect-title { font:bold 19px "Microsoft YaHei",sans-serif; color:#0a76e8; margin:0 0 5px 0; letter-spacing:1px; }
.item { color:#d81e06; font-size:11.6px; line-height:1.46; margin:0 0 3px 0; text-align:justify; }
.item b { font-weight:700; }
.pills { margin-top:7px; }
.prow { display:flex; align-items:center; gap:6px; margin-bottom:5px; flex-wrap:wrap; }
.prow .k { font:bold 13px "Microsoft YaHei",sans-serif; color:#111; flex:none; }
.pill { display:inline-block; color:#fff; border-radius:6px; padding:4px 9px; font:bold 11.6px "Microsoft YaHei",sans-serif; }
.pill.red { background:#e5352b; } .pill.blue { background:#1878ee; }

/* 思路导图：纯 CSS 行结构，连线用绝对定位细线，保证与方框严格对齐 */
.map { position:relative; margin-top:3px; padding-left:63px; }
.map:before { content:""; position:absolute; left:47px; top:10px; bottom:10px; width:1px; background:#333; }
.mrow { position:relative; display:flex; align-items:center; margin-bottom:4px; }
.mtag { position:absolute; left:-63px; top:50%; transform:translateY(-50%); width:45px; height:18px;
  line-height:16px; border:1px solid #333; background:#fff; text-align:center;
  font:9.5px "Microsoft YaHei",sans-serif; }
.mconn { position:absolute; left:-16px; top:50%; width:15px; height:1px; background:#333; }
.mnode { flex:1; min-width:0; border:1px solid #333; background:#fff; padding:2px 4px;
  font-size:10.2px; line-height:1.3; font-family:"SimSun","STSong",serif; }

/* ---------- 第三页：试题原题 ---------- */
.p3 .wrap { position:absolute; left:26mm; right:26mm; top:24mm; bottom:22mm; background:#f4f4f4; padding:26px 32px; }
.p3 .quote { font:bold 96px Georgia,serif; color:#c9c9c9; line-height:.7; margin-bottom:16px; }
.p3 h1 { font:bold 22px "Microsoft YaHei",sans-serif; color:#0a76e8; margin:0 0 20px 0; }
.p3 p { font-size:19px; line-height:2.05; color:#3c3c3c; margin:0 0 16px 0; font-family:"Microsoft YaHei",sans-serif; }
.p3 .meta { position:absolute; right:32px; top:16px; font-size:13px; color:#888; }
'''

# 关键修复：用 transform 缩放并把布局宽度补偿为 100/z%，视觉宽度恒等于栏宽；
# 旧版用 zoom 会让实际渲染宽度超出栏宽，导致右侧文字被裁切。
JS = r'''
<script>
function fitAll(){
  document.querySelectorAll('.fit').forEach(function(box){
    var inner = box.querySelector('.fit-inner');
    if (!inner) return;
    inner.style.transform = 'none';
    inner.style.width = '100%';
    var avail = box.clientHeight - 2;
    if (avail <= 0) return;
    var need = inner.scrollHeight;
    if (need <= avail) return;
    var z = 1;
    for (var i = 0; i < 12 && need * z > avail; i++) {
      z = Math.max(0.30, (avail / need) * 0.985);
      inner.style.transform = 'scale(' + z.toFixed(4) + ')';
      inner.style.width = (100 / z).toFixed(2) + '%';
      need = inner.scrollHeight;
    }
  });
}
window.addEventListener('load', fitAll);
fitAll();
</script>
'''


# ---------------------------------------------------------------- page builders

def paras(items, numcls):
    return '\n'.join(
        f'<p class="para"><span class="num {numcls}">{i}</span>{rich(t)}</p>'
        for i, t in enumerate(items, 1))


def page1(d):
    meta = d['meta']
    name = (meta.get('name') or '').strip()
    cls = (meta.get('class') or '').strip()
    school = (meta.get('school') or '').strip()
    pill = ''
    if name or cls:
        pill = ('<div class="namepill yh">'
                + (f'<b>{esc(name)}</b>' if name else '')
                + (f'<span>{esc(cls)}</span>' if cls else '') + '</div>')
    notes = '\n'.join(
        f'<div class="note"><span class="num num-r">{i}</span>{rich(t)}</div>'
        for i, t in enumerate(d['upgrade_notes'], 1))
    return f'''<div class="page p1">
<div class="frame"></div>
{pill}
<div class="hdsmall">{esc(school)}</div>
<div class="hdrule"></div>
<div class="tag chev tag-orange yh">原文</div>
<div class="tag chev tag-green yh">升格文</div>
<div class="tag tag-blue yh">段落升格批注</div>
<div class="cols">
  <div class="col col-l fit"><div class="fit-inner">{paras(d['original'], 'num-o')}</div></div>
  <div class="col col-m fit"><div class="fit-inner"><h2>{esc(d['upgraded_title'])}</h2>{paras(d['upgraded'], 'num-g')}</div></div>
  <div class="col col-r fit"><div class="fit-inner">{notes}</div></div>
</div>
<div class="ubar"><span class="lab yh">升格说明</span><div class="txt">{rich(d['upgrade_summary'])}</div></div>
</div>'''


def mindmap_html(mm):
    rows = []
    if mm.get('opening'):
        rows.append(('开头', mm['opening']))
    if mm.get('thesis'):
        rows.append(('中心论点', mm['thesis']))
    for i, layer in enumerate(mm.get('layers', [])):
        rows.append(('主体' if i == 0 else '', layer))
    if mm.get('ending'):
        rows.append(('结尾', mm['ending']))
    if not rows:
        return ''
    out = ['<div class="map">']
    for tag, text in rows:
        taghtml = f'<div class="mtag">{esc(tag)}</div>' if tag else ''
        out.append(f'<div class="mrow">{taghtml}<div class="mconn"></div>'
                   f'<div class="mnode">{esc(plain(text))}</div></div>')
    out.append('</div>')
    return ''.join(out)


def annotations_html(groups):
    out = []
    for g in groups:
        out.append('<div class="grp">')
        out.append(f'<div class="lab">{esc(g["label"])}</div>')
        out.append(f'<p><b>【评】</b>{rich(g["ping"])}</p>')
        out.append(f'<p><b>【改】</b>{rich(g["gai"])}</p>')
        out.append('</div>')
    return '\n'.join(out)


def photo_html(src, mode):
    """mode: full | left | right。单张图片时由 CSS 背景裁成左右两半。"""
    if mode == 'full':
        return f'<div class="photo"><img src="{file_uri(src)}" alt="作文扫描件"></div>'
    pos = 'left top' if mode == 'left' else 'right top'
    return (f'<div class="photo"><div class="split" style="background-image:url(\'{file_uri(src)}\');'
            f'background-size:200% auto;background-position:{pos};"></div></div>')


def page2(d):
    meta, sc = d['meta'], d['score']
    photos = d['_photos']
    ann = d['annotations']
    if len(photos) == 1:
        modes = ['left', 'right']
        srcs = [photos[0], photos[0]]
    else:
        modes = ['full', 'full']
        srcs = [photos[0], photos[1]]
    halves = []
    for i in range(2):
        halves.append(f'''<div class="half">{photo_html(srcs[i], modes[i])}
  <div class="ann fit"><div class="fit-inner">{annotations_html(ann[i] if i < len(ann) else [])}</div></div>
</div>''')

    side_parts = [meta.get('training', ''), meta.get('school', ''), meta.get('class', ''), meta.get('name', '')]
    side = ' '.join(esc(x).strip() for x in side_parts if (x or '').strip())

    review = '\n'.join(
        f'<p class="item"><b>【{esc(r["tag"])}】</b>{rich(r["text"])}</p>' for r in d['review'])
    sugg = '\n'.join(
        f'<p class="item"><b>【{esc(s["tag"])}】</b>{rich(s["text"])}</p>' for s in d['suggestions'])
    pills = ''.join(f'<span class="pill blue">{esc(w)}</span>' for w in d['weaknesses'])
    hw = (sc.get('handwriting') or '').strip()
    return f'''<div class="page p2">
<div class="side">{side} <small>人工智能生成</small></div>
<div class="upper">{''.join(halves)}</div>
<div class="lower">
  <div class="lcol fit"><div class="fit-inner">
    <div class="scoreline"><span class="st">总分:</span><span class="sn">{sc['total']}</span>
      <span class="ss">内容 {sc['content']} 表达 {sc['expression']} 发展 {sc['development']}</span>
      {f'<span class="sh">{esc(hw)}</span>' if hw else ''}</div>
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
    who = ' · '.join(x for x in [meta.get('school', ''), meta.get('class', ''), meta.get('name', '')] if (x or '').strip())
    return f'''<div class="page p3"><div class="wrap">
<div class="meta">{esc(who)}</div>
<div class="quote">&ldquo;</div>
<h1>{esc(meta.get('exam_title', '作文试题'))}</h1>
{ps}
</div></div>'''


def build_html(d):
    pages = [page1(d), page2(d)]
    if d['meta'].get('include_prompt', True) and d.get('prompt'):
        pages.append(page3(d))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<title>作文批改升格报告</title><style>' + CSS + '</style></head><body>'
            + '\n'.join(pages) + JS + '</body></html>')


# ---------------------------------------------------------------- main

def run_chrome(chrome, args, timeout=180):
    return subprocess.run(
        [chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
         '--allow-file-access-from-files', '--hide-scrollbars'] + args,
        capture_output=True, text=True, timeout=timeout, encoding='utf-8', errors='replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--name', default='作文批改升格报告')
    ap.add_argument('--chrome', default=None)
    ap.add_argument('--qa', action='store_true', help='额外输出低分辨率整篇预览 PNG（仅供核对版式）')
    a = ap.parse_args()

    data_path = Path(a.data).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    d = json.loads(data_path.read_text(encoding='utf-8'))

    required = ['meta', 'original', 'upgraded', 'upgraded_title', 'upgrade_notes',
                'upgrade_summary', 'annotations', 'score', 'mindmap', 'review',
                'highlight', 'weaknesses', 'suggestions', 'photos']
    for k in required:
        if k not in d:
            raise ValueError(f'缺少字段: {k}')
    if len(d['upgrade_notes']) != len(d['upgraded']):
        raise ValueError('upgrade_notes 条数必须等于 upgraded 段数')
    if len(d['review']) != 5 or len(d['suggestions']) != 4:
        raise ValueError('review 需 5 条、suggestions 需 4 条')
    if len(d['annotations']) != 2:
        raise ValueError('annotations 必须是长度 2 的数组（对应左右两栏）')

    # 字数校验：高考作文不少于 800 字
    up_chars = sum(count_cn(t) for t in d['upgraded'])
    orig_chars = sum(count_cn(t) for t in d['original'])
    if up_chars < 800:
        raise ValueError(
            f'升格文仅 {up_chars} 字，不足高考要求的 800 字。请按 references/writing-style.md '
            f'把升格文扩写到 850–1000 字后重跑。')
    if orig_chars < 500:
        print(f'⚠️  提示：OCR 原文仅 {orig_chars} 字，可能识别不全，请复核扫描件。')

    assets = Path(__file__).resolve().parent.parent / 'assets'
    photos = []
    for i, p in enumerate(d['photos']):
        if p == '__PHOTO1__':
            p = str(assets / 'demo_photo_1.png')
        elif p == '__PHOTO2__':
            p = str(assets / 'demo_photo_2.png')
        if not Path(p).is_file():
            raise FileNotFoundError(f'作文扫描件不存在: {p}')
        photos.append(p)
    d['_photos'] = photos[:2]

    chrome = find_chrome(a.chrome)
    pages = 3 if (d['meta'].get('include_prompt', True) and d.get('prompt')) else 2

    with tempfile.TemporaryDirectory(prefix='essay_render_') as td:
        td = Path(td)
        full = out / 'report.html'
        full.write_text(build_html(d), encoding='utf-8')

        pdf = out / f'{a.name}.pdf'
        run_chrome(chrome, [
            f'--user-data-dir={td / "profile_pdf"}',
            '--no-pdf-header-footer',
            '--virtual-time-budget=3000',
            f'--print-to-pdf={pdf}',
            full.as_uri(),
        ])
        if not pdf.is_file():
            raise RuntimeError('PDF 生成失败')
        print(f'PDF  {pdf.name}  {pdf.stat().st_size} bytes  页数={pages}')
        print(f'     原文 {orig_chars} 字 / 升格文 {up_chars} 字')

        if a.qa:
            qa = out / '_qa'
            qa.mkdir(exist_ok=True)
            shot = qa / 'preview.png'
            run_chrome(chrome, [
                f'--user-data-dir={td / "profile_qa"}',
                '--force-device-scale-factor=1',
                f'--window-size=1123,{794 * pages}',
                '--virtual-time-budget=3000',
                f'--screenshot={shot}',
                full.as_uri(),
            ])
            print(f'QA   {shot}  （仅供核对版式，不作为交付物）')

    print('输出目录:', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())

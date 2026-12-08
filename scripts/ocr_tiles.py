#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描件放大分块工具 —— 用于提高手写作文 OCR 准确率。

把一张作文扫描件按横向条带切开并放大，输出若干 PNG，供逐块识别潦草字迹。
依赖：Python 3 标准库 + 本机 Chrome / Edge。

用法：
  python ocr_tiles.py --image scan.jpg --out ./tiles            # 默认 3 条
  python ocr_tiles.py --image scan.jpg --out ./tiles --rows 5   # 字迹潦草时切细
  python ocr_tiles.py --image scan.jpg --out ./tiles --crop 0,0,1200,800   # 只看某一块
可选：
  --width 1500   每块输出宽度（默认 1500px，越大越清晰但更慢）
  --chrome <path>
"""

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


def image_size(path):
    with open(path, 'rb') as f:
        head = f.read(32)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            f.seek(16)
            return struct.unpack('>II', f.read(8))
        if head[:2] == b'\xff\xd8':
            f.seek(2)
            while True:
                b = f.read(1)
                if not b:
                    break
                if b != b'\xff':
                    continue
                marker = f.read(1)
                if marker in (b'\xd8', b'\xd9'):
                    continue
                if marker[0] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    f.read(3)
                    h, w = struct.unpack('>HH', f.read(4))
                    return w, h
                length = struct.unpack('>H', f.read(2))[0]
                f.seek(length - 2, 1)
    raise ValueError(f'无法解析图片尺寸: {path}')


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
    raise RuntimeError('未找到 Chrome / Edge，请用 --chrome 指定')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--rows', type=int, default=3)
    ap.add_argument('--width', type=int, default=1500)
    ap.add_argument('--crop', default=None, help='x,y,w,h（原始像素）')
    ap.add_argument('--chrome', default=None)
    a = ap.parse_args()

    src = Path(a.image).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    iw, ih = image_size(src)

    if a.crop:
        cx, cy, cw, ch = [int(v) for v in a.crop.split(',')]
        cx, cy = max(0, cx), max(0, cy)
        cw, ch = min(cw, iw - cx), min(ch, ih - cy)
    else:
        cx, cy, cw, ch = 0, 0, iw, ih

    rows = max(1, a.rows)
    overlap = int(ch * 0.06)
    band = (ch + overlap * (rows - 1)) // rows
    scale = a.width / cw
    chrome = find_chrome(a.chrome)
    uri = src.as_uri()

    with tempfile.TemporaryDirectory(prefix='ocr_tiles_') as td:
        td = Path(td)
        results = []
        for i in range(rows):
            y = cy + i * (band - overlap)
            h = min(band, cy + ch - y)
            if h <= 0:
                break
            wpx, hpx = int(cw * scale), int(h * scale)
            html = (
                '<!doctype html><meta charset="utf-8"><style>'
                'html,body{margin:0;padding:0;background:#fff;overflow:hidden}'
                f'#c{{width:{wpx}px;height:{hpx}px;overflow:hidden;position:relative}}'
                f'img{{position:absolute;left:{-int(cx*scale)}px;top:{-int(y*scale)}px;'
                f'width:{int(iw*scale)}px;height:{int(ih*scale)}px}}'
                f'</style><div id="c"><img src="{uri}"></div>')
            hp = td / f'tile_{i+1}.html'
            hp.write_text(html, encoding='utf-8')
            target = out / f'tile_{i+1}.png'
            subprocess.run(
                [chrome, '--headless=new', '--disable-gpu', '--no-first-run',
                 '--disable-extensions', '--allow-file-access-from-files', '--hide-scrollbars',
                 f'--user-data-dir={td / ("p" + str(i))}',
                 '--force-device-scale-factor=1', '--virtual-time-budget=2000',
                 f'--window-size={wpx},{hpx}', f'--screenshot={target}', hp.as_uri()],
                capture_output=True, text=True, timeout=90,
                encoding='utf-8', errors='replace')
            if target.is_file():
                results.append(str(target))
                print(f'{target}  {wpx}x{hpx}')
        if not results:
            raise RuntimeError('分块渲染失败')
    print(f'共 {len(results)} 块，原始尺寸 {iw}x{ih}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
